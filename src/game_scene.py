import math
from pathlib import Path

import pygame

from src.camera.camera import Camera
from src.iso_math.iso_grid import IsoGrid
from src.iso_math.tile_set import Tile, TileSet, TileType
from src.map_gen import VoronoiMapGenerator
from src.object_class.character import Character
from src.object_class.entity import FOOT_RADIUS
from src.object_class.fire_ball import FireBall
from src.object_class.monster_spawner import load_monster_assets, spawn_monsters
from src.object_class.starting_items import give_starting_items
from src.pause_menu import PauseAction, PauseMenu
from src.scene_base import BaseScene
from src.scenes import Scene
from src.settings_config import SETTINGS_PATH, load_settings
from src.ui.inventory_ui import InventoryUI
from src.ux.attack_mapping import MouseTarget, aoe_tiles
from src.ux.audio_manager import AudioManager
from src.ux.zones import AreaZone

PLAYER_SPEED = 3
FIREBALL_COOLDOWN_MS = 3000
FIREBALL_RADIUS = 1
FIREBALL_SPREAD = 1
FIREBALL_COLOR = (255, 110, 20)
ATTACK_DURATION = 2000
FPS = 60
DEBUG_OVERLAY = False

SPRITE_DIR = Path(__file__).resolve().parent / "assets" / "sprites"
TILE_DIR = Path(__file__).resolve().parent / "assets" / "tiles"
CHARACTER_DIR = SPRITE_DIR / "Adventurer"
ENEMY_COUNT = 4
ENEMY_MIN_DISTANCE = 4  # tiles (Manhattan) from the player spawn and from each other


# Slash info will move to weapon
SLASH_MS = 150
ACTIONS_DIR = Path(__file__).resolve().parent / "assets" / "actions"
SLASH_FILE = "test_slash_reference.png"  # slash image inside ACTIONS_DIR; rename to match your file
SLASH_ANGLES = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}

# (key, (dx, dy)) in the order they are applied each frame.
# Now with grid positions rather than pixel screen position
MOVE_KEYS = [
    (pygame.K_w, (-1, -1), (0, -1)),   # up
    (pygame.K_s, (1, 1), (0, 1)),      # down
    (pygame.K_a, (1, -1), (-1, 0)),    # left
    (pygame.K_d, (-1, 1), (1, 0)),     # right
]


MAX_SPEED = 180      # px/s  (your old 3 px/frame at 60 FPS)
ACCEL = 1200         # px/s² while a key is held
FRICTION = 1600      # px/s² when no key is held


BACKGROUND_COLOR = (0, 0, 0)
TILE_SCALE = 3

# Stage size in tiles. There is no camera yet, so the whole stage must fit on screen:
# at TILE_SCALE 3 a 1280x720 window holds rows + cols <= 26 (12x12 is 1152x624 px).
STAGE_ROWS = 32
STAGE_COLS = 32

TILESET = TileSet(
    {
        Tile.VOID: TileType("void", walkable=False),
        Tile.WATER: TileType("water", "WaterTile.png", walkable=False),
        Tile.GRASS_CLEAN: TileType("grass", "Grass_Clean_Tile.png", walkable=True),
        Tile.LIGHT_DIRT: TileType("light", "Light_Dirt_Tile.png", walkable=True),
        Tile.MED_DIRT: TileType("med", "Med_Dirt_Tile.png", walkable=True),
        Tile.DARK_DIRT: TileType("dark", "Dark_Dirt_Tile.png", walkable=True),
        Tile.SMALL_ROCK: TileType("small_rock", "Small_Rock_Tile.png", walkable=True),
        Tile.MEDIUM_ROCK: TileType("medium_rock", "Med_Rock_Tile.png", walkable=True),
        Tile.LARGE_ROCK: TileType(
            "large_rock", "Large_Rock_Tile.png", walkable=False, sight_blocking=True
        ),  # sight_blocking also stops projectiles
    }
)

MAP_GENERATOR = VoronoiMapGenerator(Tile, TILESET)


def generate_stage(seed=None):
    """A new random stage. Pass a seed to rebuild the same one (e.g. for multiplayer)."""
    return MAP_GENERATOR.generate(STAGE_ROWS, STAGE_COLS, seed=seed)


def draw_slash(
        screen,
        slash_image,
        player,
        now,
        cam
):
    weapon = player.equipped_item
    elapsed = now - player.last_attack_time
    if weapon is None or elapsed >= SLASH_MS:
        return
    rect = weapon.attack_rect(player.hurtbox.center, player.facing)
    rect = rect.move(-cam.ix, -cam.iy)
    img = pygame.transform.scale(slash_image, rect.size)
    img = pygame.transform.rotate(img, SLASH_ANGLES.get(tuple(player.facing), 0))
    img.set_alpha(int(255 * (1 - elapsed / SLASH_MS)))
    screen.blit(img, img.get_rect(center=rect.center))


def draw_health_bar(screen, entity, cam):
    box = entity.hurtbox.move(-cam.ix, -cam.iy)
    bar_rect = pygame.Rect(box.x, box.y - 8, box.width, 5)
    fill = bar_rect.copy()
    fill.width = int(bar_rect.width * entity.health / entity.max_health)
    pygame.draw.rect(screen, (40, 0, 0), bar_rect)
    pygame.draw.rect(screen, (220, 30, 30), fill)
    pygame.draw.rect(screen, (0, 0, 0), bar_rect, width=1)


def generate_enemies(grid, spawn_tiles, rng=None):
    """One random monster on each (row, col) in spawn_tiles (see monster_spawner.SPAWN_TABLE).

    Pass a seed or random.Random as rng to get the same monsters again.
    """
    return spawn_monsters(grid, spawn_tiles, rng=rng)


def load_sprite(filename):
    """Needs the display to exist (convert_alpha)."""
    return pygame.image.load(str(SPRITE_DIR / filename)).convert_alpha()


def load_environment_tile(filename):
    """Needs the display to exist (convert_alpha)."""
    return pygame.image.load(str(TILE_DIR / filename)).convert_alpha()


def _is_key(event, key):
    return event.type == pygame.KEYDOWN and event.key == key


class GameScene(BaseScene):
    """The playable world: movement, combat, inventory and pause menu."""

    FPS = FPS

    def __init__(self, screen, seed=None, audio=None):
        super().__init__(screen)
        self.audio = audio
        self.footstep_timer = 0
        self.footstep_interval = 350
        screen_size = screen.get_size()

        # Load assets.
        TILESET.load(load_environment_tile, TILE_SCALE)
        load_monster_assets(SPRITE_DIR)
        Character.load_assets(CHARACTER_DIR)
        self.slash_image = pygame.image.load(str(ACTIONS_DIR / SLASH_FILE)).convert_alpha()

        # Stage and grid. The same seed rebuilds the same stage.
        self.stage = generate_stage(seed)
        self.grid = IsoGrid(self.stage.tiles, TILESET, *screen_size)
        self.background = self.grid.render(BACKGROUND_COLOR)

        # Player data.
        self.player = Character(*self.stage.spawn)
        self.player.set_collision_map(self.grid)
        give_starting_items(self.player)

        enemy_tiles = self.stage.pick_spawn_tiles(
            ENEMY_COUNT, rng=self.stage.seed, min_distance=ENEMY_MIN_DISTANCE
        )
        # Seeded from the stage, so the same seed brings back the same monsters.
        self.enemies = generate_enemies(self.grid, enemy_tiles, rng=f"{self.stage.seed}:monsters")
        self.projectiles = []  # in flight; the scene owns them, so they outlive their shooter
        self.inventory_ui = InventoryUI(self.player.inventory, self.player)
        self.pause_menu = PauseMenu()
        self.inventory_open = False
        self.pause_open = False

        # Time spent in a menu, so enemy and weapon timers freeze while open.
        self.paused_ms = 0
        self.now = 0

        # Create Camera and pass screen size and actual pixel size of the screen
        self.camera = Camera(*screen_size, self.grid.map_w, self.grid.map_h)
        self.camera.follow(self.player.hurtbox)

        # attack being held or not
        self.attack_held = False

        # lingering spell areas (fireball)
        self.zones = []
        self.last_fireball = -FIREBALL_COOLDOWN_MS

        # reimplementation of debug
        self.debug = DEBUG_OVERLAY
        self.debug_font = pygame.font.Font(None, 20)

    @property
    def frozen(self):
        """True while an overlay menu is open and the world should not advance."""
        return self.inventory_open or self.pause_open

    # ---------- BaseScene hooks
    def begin_frame(self, dt):
        if self.frozen:
            self.attack_held = False
            self.paused_ms += dt
        self.now = pygame.time.get_ticks() - self.paused_ms

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return Scene.QUIT
        elif _is_key(event, pygame.K_F3):
            self.debug = not self.debug
        elif _is_key(event, pygame.K_ESCAPE):
            self._handle_escape()
        elif self.pause_open:
            return self._handle_pause_event(event)
        elif _is_key(event, pygame.K_i):
            self.inventory_open = not self.inventory_open
            if self.audio is not None:
                if self.inventory_open:
                    self.audio.play_sound("inventory_open")
                else:
                    self.audio.play_sound("inventory_close")
        elif _is_key(event, pygame.K_1) and not self.frozen:
            self._cast_fireball()
        elif _is_key(event, pygame.K_SPACE) and not self.frozen:
            self.player.start_dash(self.now)
        elif event.type == pygame.MOUSEWHEEL and not self.frozen:
            self.camera.change_zoom(1.1 ** event.y)
        elif self.inventory_open:
            self.inventory_ui.handle_event(event, self.screen.get_size())
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.attack_held = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.attack_held = False
        return None

    def update(self, dt):
        if not self.frozen:
            dt_ms = min(max(dt, 0), 50)
            dt_seconds = dt_ms / 1000.0

            # Process movement once, using grid coordinates.
            moving = self._handle_movement(dt_seconds)
            self._handle_footsteps(moving, dt_ms)

            # Update animation using milliseconds.
            self.player.update(moving, dt_ms)

            # Update enemies, objects, and other world systems.
            self._update_world()

            # Camera follows the player's pixel-space hurtbox.
            self.camera.follow(self.player.hurtbox)

    def draw(self):
        cam = self.camera

        # Create a temporary surface representing the camera's view of the world.
        # Its dimensions are based on the visible world area, not the screen size.
        view = pygame.Surface(cam.view_size())
        view.fill(BACKGROUND_COLOR)

        # background: negative offset also handles zoomed-out views bigger than the map
        view.blit(self.background, (-cam.ix, -cam.iy))

        self._draw_zones(view, cam)
        self._draw_characters(view, cam)
        for enemy in self.enemies:
            if enemy.is_alive():
                draw_health_bar(view, enemy, cam)
        draw_slash(view, self.slash_image, self.player, self.now, cam)

        if self.debug:
            self._draw_debug_world(view, cam)

        w, h = cam.view_size()

        # Scale the entire camera surface according  to the current zoom level.
        # zoom larger than 1, makes world bigger
        # zoom less than 1, shrinks world
        scaled = pygame.transform.scale(view, (round(w * cam.zoom), round(h * cam.zoom)))
        self.screen.blit(scaled, (0, 0))
        self._draw_player_health()

        if self.debug:
            self._draw_debug_hud()

        # screen-space overlays: not zoomed
        if self.inventory_open:
            self.inventory_ui.draw(self.screen)
        if self.pause_open:
            self.pause_menu.draw(self.screen)


    # ---------- event helpers
    def _handle_escape(self):
        """Esc backs out one layer: pause menu -> inventory -> open the pause menu."""
        if self.pause_open:
            self.pause_open = False
        elif self.inventory_open:
            self.inventory_open = False
            if self.audio is not None:
                self.audio.play_sound("inventory_close")
        else:
            self.pause_open = True
            self.pause_menu.reset()

    def _handle_pause_event(self, event):
        """Route an event to the pause menu. Return Scene.QUIT if Quit was chosen."""
        action = self.pause_menu.handle_event(event, self.screen.get_size())
        if action is not None and self.audio is not None:
            self.audio.play_sound("menu_select")
        if action == PauseAction.CONTINUE:
            self.pause_open = False
        elif action == PauseAction.QUIT:
            return Scene.QUIT
        return None

    def _handle_footsteps(self, moving, dt_ms):
        if self.audio is None:
            return

        if moving:
            self.footstep_timer += dt_ms

            if self.footstep_timer >= self.footstep_interval:
                self.audio.play_sound("footstep")
                self.footstep_timer = 0
        else:
            self.footstep_timer = 0

    # ---------- update helpers
    def _handle_movement(self, dt):
        """Move and turn the player using WASD in isometric grid coordinates."""

        if self.player.attacking:   # rooted until the swing finishes
            return False

        if self.player.dashing(self.now):
            speed = self.player.DASH_DISTANCE / (self.player.DASH_MS / 1000)  # tiles per second
            drow, dcol = self.player.dash_dir
            return self.player.move(drow * speed * dt, dcol * speed * dt)

        keys = pygame.key.get_pressed()

        drow = 0
        dcol = 0

        for key, (kr, kc), facing in MOVE_KEYS:
            if keys[key]:
                drow += kr
                dcol += kc

                if not self.attack_held:
                    self.player.facing = facing

                    if facing[0] != 0:
                        self.facing_right = facing[0] > 0

        if drow == 0 and dcol == 0:
            return False

        # Normalize diagonal movement.
        length = math.hypot(drow, dcol)
        drow /= length
        dcol /= length

        # PLAYER_SPEED is measured in grid tiles per second.
        speed = self.player.stat.affect_speed
        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            speed *= self.player.SPRINT_MULTIPLIER

        return self.player.move(
            drow * speed * dt,
            dcol * speed * dt
        )

    def _handle_mouse_attack(self):
        mouse_target = MouseTarget.from_screen(
            screen_pos=pygame.mouse.get_pos(),
            camera=self.camera,
            grid=self.grid,
        )

        # the aim method will return a SpriteDirection and a aim_result tuple
        # so (SriteDirection.S, (0, 1))
        aim_result = mouse_target.aim(
            row=self.player.row,
            col=self.player.col,
        )

        if aim_result is None:
            return

        _, facing = aim_result
        previous_attack_time = self.player.last_attack_time
        hits = self.player.attack(self.enemies, self.now, facing)

        if self.audio is not None:
            if self.player.last_attack_time != previous_attack_time:
                self.audio.play_sound("sword_attack")

            if hits:
                self.audio.play_sound("enemy_hit")

                if any(not enemy.is_alive() for enemy in hits):
                    self.audio.play_sound("enemy_death")

    def _cast_fireball(self):
        """Key 1: throw a fireball at the mouse; it bursts into a fire area where it lands."""
        if self.now - self.last_fireball < FIREBALL_COOLDOWN_MS:
            return
        self.last_fireball = self.now
        target = MouseTarget.from_screen(pygame.mouse.get_pos(), self.camera, self.grid)
        self.projectiles.append(
            FireBall(
                self.player.hurtbox.center, (target.x, target.y),
                grid=self.grid, owner=self.player,
            )
        )

    def _update_zones(self):
        targets = [self.player, *self.enemies]  # remove the player to avoid friendly fire
        for zone in self.zones:
            zone.update(self.now, targets)
        self.zones = [z for z in self.zones if not z.expired(self.now)]

    def _draw_zones(self, view, cam):
        for zone in self.zones:
            fade = max(0.0, 1 - (self.now - zone.start) / zone.duration_ms)
            overlay = pygame.Surface(view.get_size(), pygame.SRCALPHA)
            for r, c in zone.tiles:
                points = [(x - cam.ix, y - cam.iy) for x, y in self.grid.tile_diamond(r, c)]
                pygame.draw.polygon(overlay, (*FIREBALL_COLOR, int(150 * fade)), points)
            view.blit(overlay, (0, 0))

    def _update_world(self):
        """Advance the player's attack and every enemy, then drop finished corpses."""
        self._update_zones()
        if self.attack_held:
            self._handle_mouse_attack()

        previous_health = self.player.health

        for enemy in self.enemies:
            enemy.update(self.player, self.now)
            self.projectiles.extend(enemy.take_projectiles())
        self._update_projectiles()

        if self.audio is not None and self.player.health < previous_health:
            self.audio.play_sound("player_damage")
        self.enemies = [e for e in self.enemies if not e.removable]


    def _update_projectiles(self):
        """Move every projectile and drop finished ones.

        The player's projectiles hit enemies; enemy projectiles hit the player.
        A fireball that has stopped bursts into a fire zone where it landed.
        """
        for projectile in self.projectiles:
            targets = self.enemies if projectile.owner is self.player else (self.player,)
            projectile.update(self.now, targets)
            if isinstance(projectile, FireBall) and projectile.burst_point is not None:
                row, col = self.grid.world_to_grid(*projectile.burst_point)
                center = (math.floor(row + 0.5), math.floor(col + 0.5))
                tiles = aoe_tiles(center, FIREBALL_RADIUS, FIREBALL_SPREAD, grid=self.grid)
                self.zones.append(AreaZone(tiles, self.now))
                projectile.burst_point = None  # only burst once
        self.projectiles = [p for p in self.projectiles if not p.finished]

    # ---------- draw helpers
    def _draw_characters(self, surface, cam):
        """contain and draw all the different drawable characters."""
        # camera offset, also negative so that it moves opposite to player
        off = (-cam.ix, -cam.iy)

        # Every character and projectile draws its own sprite. Sorting by the y of the
        # point on the ground below it (feet, or under a flying projectile) puts whoever
        # is lower on screen in front.
        drawables = [(e.movement_hitbox.bottom, e) for e in (self.player, *self.enemies)]
        drawables += [(p.ground_point[1], p) for p in self.projectiles]
        for _, drawable in sorted(drawables, key=lambda item: item[0]):
            drawable.draw(surface, off)

    def _draw_debug_world(self, view, cam):
        """
        Draw world-space debugging shapes onto the camera surface.

        These shapes are drawn before zooming, meaning they
        scale along with the game world
        """
        grid = self.grid
        off = (-cam.ix, -cam.iy)

        # Create a rectangle  representing the currently visible world area.
        # Inflate it slightly so nearby tiles outside the camera boundary
        # can still be considered when drawing debug info
        visible = pygame.Rect(
            cam.ix,
            cam.iy,
            *cam.view_size()
        ).inflate(
            grid.tile_w * 2,
            grid.tile_h * 2
        )

        # Tile diamonds: green = walkable, red = blocked. Skip tiles outside the view.
        for r in range(grid.rows):
            for c in range(len(grid.tile_map[r])):
                cx, cy = grid.tile_center(r, c)

                # skip tiles whose centers are outside the visible area boundary
                if not visible.collidepoint(cx, cy):
                    continue
                walkable = TILESET.is_walkable(grid.tile_map[r][c])
                # Select a debug color based on walkability.
                colour = (0, 255, 0) if walkable else (255, 0, 0)

                # Get the four corners of the isometric tile diamond.
                # Apply the camera offset to each point
                points = [
                    (x + off[0], y + off[1])
                    for x, y in grid.tile_diamond(r, c)
                ]

                pygame.draw.polygon(view, colour, points, 1)

        # Entities: player in cyan, enemies in yellow
        entities = [(self.player, (0, 255, 255))] + [(e, (255, 255, 0)) for e in self.enemies]

        # Define the four corners of the square footprint used
        # by the character's collision checks
        corners = [(-FOOT_RADIUS, -FOOT_RADIUS), (-FOOT_RADIUS, FOOT_RADIUS),
                   (FOOT_RADIUS, FOOT_RADIUS), (FOOT_RADIUS, -FOOT_RADIUS)]

        # draw debugging info for every entity
        for entity, colour in entities:
            pygame.draw.rect(view, colour, entity.hurtbox.move(*off), width=1)
            pygame.draw.rect(view, (255, 0, 0), entity.movement_hitbox.move(*off), width=1)

            # The square footprint that _can_stand tests, as it appears on screen (a diamond)
            points = []
            for dr, dc in corners:
                # Convert each footprint corner from grid coordinates
                # into world pixel coordinates
                x, y = grid.grid_to_world(
                    entity.row + dr,
                    entity.col + dc
                )

                # Apply the camera offset to position the point on the view.
                points.append((x + off[0], y + off[1]))
            pygame.draw.polygon(view, (255, 140, 0), points, 1)

            # Anchor point: the exact grid position
            ax, ay = grid.grid_to_world(entity.row, entity.col)
            pygame.draw.circle(
                view, (255, 255, 255), (round(ax + off[0]), round(ay + off[1])), 2
            )

        # Weapon hit area, only while the swing is active
        weapon = self.player.equipped_item
        if weapon and self.now - self.player.last_attack_time < SLASH_MS:
            rect = weapon.attack_rect(self.player.hurtbox.center, self.player.facing)
            pygame.draw.rect(view, (255, 0, 255), rect.move(*off), width=1)

        # Projectile hitboxes
        for projectile in self.projectiles:
            pygame.draw.rect(view, (255, 60, 60), projectile.hitbox.move(*off), width=1)

    def _tile_name(self, row, col):
        """
        Return the readable name of a tile at a given grid position,

        The tile map stores integer values rather than Tile enum members,
        so Tile() converts the integer into its corresponding enum.
        """
        try:
            return Tile(self.grid.tile_at_grid(row, col)).name
        except ValueError:
            return "UNKNOWN"

    def _draw_player_health(self):
        # Calculate the percentage of remaining health
        health = self.player.health
        max_health = self.player.max_health
        ratio = health / max_health if max_health > 0 else 0
        ratio = max(0, min(1, ratio))

        # Health bar background
        pygame.draw.rect(self.screen, (45, 25, 25),
                         (20, 20, 220, 22))

        # Remaining health
        pygame.draw.rect(self.screen, (50, 180, 70),
                         (20, 20, int(220 * ratio), 22))

        # Health bar border
        pygame.draw.rect(self.screen, (220, 220, 220),
                         (20, 20, 220, 22), 2)

        # Display current and maximum health
        label = self.debug_font.render(
            f"HP: {health}/{max_health}", True, (255, 255, 255)
        )
        self.screen.blit(label, (26, 46))

    def _draw_debug_hud(self):
        """
        Draw screen-space debugging information.
        """
        # Get references to the camera, player, and isometric grid.
        cam, player, grid = self.camera, self.player, self.grid

        # Get the current mouse postion in screen coordinates.
        mouse = pygame.mouse.get_pos()

        # Convert the mouse position from screen coordinates
        # into world coordinates using the camera.
        mrow, mcol = grid.world_to_grid(*cam.to_world(*mouse))

        # Prepare the debugging information to display.
        lines = [
            f"FPS {self.clock.get_fps():.0f}",
            f"player grid ({player.row:.2f}, {player.col:.2f})",
            f"player tile {self._tile_name(player.row, player.col)}",
            f"camera ({cam.x:.0f}, {cam.y:.0f})  zoom {cam.zoom:.2f}",
            f"mouse grid ({mrow:.2f}, {mcol:.2f})  {self._tile_name(mrow, mcol)}",
            f"enemies {len(self.enemies)}",
            f"projectiles {len(self.projectiles)}",
            "F3: toggle debug",
        ]
        for i, line in enumerate(lines):
            label = self.debug_font.render(line, True, (255, 255, 255), (0, 0, 0))
            self.screen.blit(label, (8, 8 + i * 18))

def main_game(screen):
    """Scene entry point used by main.py."""
    audio = AudioManager(settings_path=SETTINGS_PATH)
    audio.load_sound("sword_attack", "sword_attack.ogg")
    audio.load_sound("footstep", "footstep.ogg")
    audio.load_sound("enemy_hit", "enemy_hit.ogg")
    audio.load_sound("player_damage", "player_damage.ogg")
    audio.load_sound("enemy_death", "enemy_death.ogg")
    audio.load_sound("inventory_open", "inventory_open.ogg")
    audio.load_sound("inventory_close", "inventory_close.ogg")
    audio.load_sound("menu_select", "menu_select.ogg")


    game = GameScene(screen, audio=audio)
    game.FPS = load_settings()["graphics"]["fps_limit"]
    game.pause_menu.enable_graphics(SETTINGS_PATH)

    return game.run()
