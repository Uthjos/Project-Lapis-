import pygame

from src.camera.camera import Camera


def test_camera_clamps_to_world():
    cam = Camera(100, 100, 400, 400)
    cam.follow(pygame.Rect(0, 0, 10, 10))
    assert (cam.x, cam.y) == (0, 0)
    cam.follow(pygame.Rect(395, 395, 10, 10))
    assert (cam.x, cam.y) == (300, 300)

def test_camera_centers_small_world():
    cam = Camera(100, 100, 60, 60)
    cam.follow(pygame.Rect(0, 0, 10, 10))
    assert cam.x == -20

def test_camera_zoom_is_clamped_and_round_trips():
    cam = Camera(100, 100, 400, 400)
    cam.change_zoom(100)
    assert cam.zoom == cam.max_zoom
    cam.x, cam.y = 30, 50
    assert cam.to_world(*cam.to_screen(70, 90)) == (70, 90)