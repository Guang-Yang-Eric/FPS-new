import math
import random
from dataclasses import dataclass
from typing import List, Optional, Tuple

import pygame
from pygame.locals import DOUBLEBUF, OPENGL
from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_LINES,
    GL_MODELVIEW,
    GL_PROJECTION,
    GL_QUADS,
    glBegin,
    glClear,
    glClearColor,
    glColor4f,
    glDrawPixels,
    glDisable,
    glEnable,
    glEnd,
    glLineWidth,
    glLoadIdentity,
    glMatrixMode,
    glPopMatrix,
    glPushMatrix,
    glRasterPos2f,
    glRotatef,
    glScalef,
    glTranslatef,
    glVertex3f,
)
from OpenGL.GLU import gluPerspective


SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 640
FOV = 75
NEAR_PLANE = 0.1
FAR_PLANE = 200.0
MOUSE_SENSITIVITY = 0.15
PLAYER_SPEED = 6.0
SPRINT_MULTIPLIER = 1.6

MAX_PITCH = 89.0
TARGET_COUNT = 12
WORLD_BOUNDS = 18.0
CUBE_SIZE = 1.0


@dataclass
class Target:
    position: pygame.Vector3
    color: Tuple[float, float, float]
    score_value: int
    hit_timer: float = 0.0

    def respawn(self) -> None:
        self.position = random_position()
        self.hit_timer = 0.0


@dataclass
class Tracer:
    start: pygame.Vector3
    end: pygame.Vector3
    ttl: float
    max_ttl: float


class FPSGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Minimal 3D FPS Prototype")
        pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), DOUBLEBUF | OPENGL)
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)

        glEnable(GL_DEPTH_TEST)
        glClearColor(0.08, 0.08, 0.1, 1.0)
        glMatrixMode(GL_PROJECTION)
        gluPerspective(FOV, SCREEN_WIDTH / SCREEN_HEIGHT, NEAR_PLANE, FAR_PLANE)
        glMatrixMode(GL_MODELVIEW)

        self.clock = pygame.time.Clock()
        self.running = True
        self.score = 0
        self.yaw = 0.0
        self.pitch = 0.0
        self.position = pygame.Vector3(0.0, 1.6, 6.0)
        self.velocity = pygame.Vector3()
        self.shake_timer = 0.0
        self.flash_timer = 0.0
        self.targets: List[Target] = self._spawn_targets()
        self.tracers: List[Tracer] = []

    def _spawn_targets(self) -> List[Target]:
        targets: List[Target] = []
        for _ in range(TARGET_COUNT):
            roll = random.random()
            if roll < 0.45:
                color = (0.2, 0.6, 1.0)
                score_value = 1
            elif roll < 0.75:
                color = (0.05, 0.05, 0.05)
                score_value = -1
            else:
                color = (0.9, 0.8, 0.2)
                score_value = 2
            targets.append(Target(random_position(), color, score_value))
        return targets

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            self._handle_events()
            self._update(dt)
            self._render(dt)
        pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._fire()

        mouse_dx, mouse_dy = pygame.mouse.get_rel()
        self.yaw += mouse_dx * MOUSE_SENSITIVITY
        self.pitch -= mouse_dy * MOUSE_SENSITIVITY
        self.pitch = max(-MAX_PITCH, min(MAX_PITCH, self.pitch))

    def _update(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        forward, right = self._camera_basis()
        move_dir = pygame.Vector3()
        if keys[pygame.K_w]:
            move_dir += forward
        if keys[pygame.K_s]:
            move_dir -= forward
        if keys[pygame.K_d]:
            move_dir += right
        if keys[pygame.K_a]:
            move_dir -= right

        if move_dir.length_squared() > 0.0:
            move_dir = move_dir.normalize()

        speed = PLAYER_SPEED * (SPRINT_MULTIPLIER if keys[pygame.K_LSHIFT] else 1.0)
        self.position += move_dir * speed * dt
        self.position.x = max(-WORLD_BOUNDS, min(WORLD_BOUNDS, self.position.x))
        self.position.z = max(-WORLD_BOUNDS, min(WORLD_BOUNDS, self.position.z))

        for target in self.targets:
            if target.hit_timer > 0:
                target.hit_timer = max(0.0, target.hit_timer - dt)

        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        for tracer in list(self.tracers):
            tracer.ttl = max(0.0, tracer.ttl - dt)
            if tracer.ttl <= 0.0:
                self.tracers.remove(tracer)

    def _camera_basis(self) -> Tuple[pygame.Vector3, pygame.Vector3]:
        forward = self._view_direction()
        forward.y = 0.0
        if forward.length_squared() > 0:
            forward = forward.normalize()
        right = pygame.Vector3(forward.z, 0.0, -forward.x)
        return forward, right

    def _view_direction(self) -> pygame.Vector3:
        yaw_rad = math.radians(self.yaw)
        pitch_rad = math.radians(self.pitch)
        return pygame.Vector3(
            math.cos(pitch_rad) * math.sin(yaw_rad),
            math.sin(pitch_rad),
            -math.cos(pitch_rad) * math.cos(yaw_rad),
        ).normalize()

    def _fire(self) -> None:
        origin = self.position.copy()
        direction = self._view_direction()
        tracer_start = origin + direction * 0.2
        hit_target, hit_point = raycast_targets(origin, direction, self.targets)
        tracer_end = hit_point if hit_point is not None else origin + direction * 60.0
        self.tracers.append(
            Tracer(start=tracer_start, end=tracer_end, ttl=0.12, max_ttl=0.12)
        )
        if hit_target is None:
            return
        hit_target.respawn()
        hit_target.hit_timer = 0.15
        self.score += hit_target.score_value
        if hit_target.score_value < 0:
            self.shake_timer = 0.2
            self.flash_timer = 0.2

    def _render(self, dt: float) -> None:
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()

        shake_x = 0.0
        shake_y = 0.0
        if self.shake_timer > 0:
            shake_strength = 0.08
            shake_x = random.uniform(-shake_strength, shake_strength)
            shake_y = random.uniform(-shake_strength, shake_strength)

        glRotatef(-self.pitch + shake_y, 1, 0, 0)
        glRotatef(-self.yaw + shake_x, 0, 1, 0)
        glTranslatef(-self.position.x, -self.position.y, -self.position.z)

        draw_floor()
        for target in self.targets:
            draw_cube(target)
        glDisable(GL_DEPTH_TEST)
        draw_tracers(self.tracers)
        glEnable(GL_DEPTH_TEST)

        draw_crosshair()
        draw_score(self.score)
        if self.flash_timer > 0:
            draw_screen_flash()

        pygame.display.flip()


def draw_cube(target: Target) -> None:
    size = CUBE_SIZE
    scale = 1.0
    if target.hit_timer > 0:
        scale = 1.2 + math.sin(target.hit_timer * 25.0) * 0.1

    glPushMatrix()
    glTranslatef(target.position.x, target.position.y, target.position.z)
    glScalef(scale, scale, scale)
    glColor4f(*target.color, 1.0)

    glBegin(GL_QUADS)
    # Front
    glVertex3f(-size, -size, size)
    glVertex3f(size, -size, size)
    glVertex3f(size, size, size)
    glVertex3f(-size, size, size)
    # Back
    glVertex3f(-size, -size, -size)
    glVertex3f(-size, size, -size)
    glVertex3f(size, size, -size)
    glVertex3f(size, -size, -size)
    # Left
    glVertex3f(-size, -size, -size)
    glVertex3f(-size, -size, size)
    glVertex3f(-size, size, size)
    glVertex3f(-size, size, -size)
    # Right
    glVertex3f(size, -size, -size)
    glVertex3f(size, size, -size)
    glVertex3f(size, size, size)
    glVertex3f(size, -size, size)
    # Top
    glVertex3f(-size, size, -size)
    glVertex3f(-size, size, size)
    glVertex3f(size, size, size)
    glVertex3f(size, size, -size)
    # Bottom
    glVertex3f(-size, -size, -size)
    glVertex3f(size, -size, -size)
    glVertex3f(size, -size, size)
    glVertex3f(-size, -size, size)
    glEnd()

    glPopMatrix()


def draw_floor() -> None:
    glColor4f(0.2, 0.22, 0.25, 1.0)
    size = WORLD_BOUNDS
    glBegin(GL_QUADS)
    glVertex3f(-size, 0.0, -size)
    glVertex3f(size, 0.0, -size)
    glVertex3f(size, 0.0, size)
    glVertex3f(-size, 0.0, size)
    glEnd()

    glColor4f(0.15, 0.16, 0.18, 1.0)
    glLineWidth(1.0)
    glBegin(GL_LINES)
    for i in range(-int(size), int(size) + 1, 2):
        glVertex3f(i, 0.01, -size)
        glVertex3f(i, 0.01, size)
        glVertex3f(-size, 0.01, i)
        glVertex3f(size, 0.01, i)
    glEnd()


def draw_crosshair() -> None:
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glColor4f(1.0, 1.0, 1.0, 0.8)
    glLineWidth(2.0)
    glBegin(GL_LINES)
    glVertex3f(-0.02, 0.0, 0.0)
    glVertex3f(0.02, 0.0, 0.0)
    glVertex3f(0.0, -0.02, 0.0)
    glVertex3f(0.0, 0.02, 0.0)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_score(score: int) -> None:
    font = pygame.font.Font(None, 32)
    text = font.render(f"Score: {score}", True, (240, 240, 240))
    text_data = pygame.image.tostring(text, "RGBA", True)
    width, height = text.get_size()

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    x_pos = 0.98 - (width / SCREEN_WIDTH) * 2.0
    glRasterPos2f(x_pos, 0.9)
    glDrawPixels(width, height, 0x1908, 0x1401, text_data)

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_tracers(tracers: List[Tracer]) -> None:
    glLineWidth(3.0)
    glBegin(GL_LINES)
    for tracer in tracers:
        alpha = tracer.ttl / tracer.max_ttl if tracer.max_ttl > 0 else 0.0
        glColor4f(1.0, 0.9, 0.4, alpha)
        glVertex3f(tracer.start.x, tracer.start.y, tracer.start.z)
        glVertex3f(tracer.end.x, tracer.end.y, tracer.end.z)
    glEnd()


def draw_screen_flash() -> None:
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glColor4f(0.6, 0.0, 0.0, 0.2)
    glBegin(GL_QUADS)
    glVertex3f(-1, -1, 0)
    glVertex3f(1, -1, 0)
    glVertex3f(1, 1, 0)
    glVertex3f(-1, 1, 0)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def random_position() -> pygame.Vector3:
    return pygame.Vector3(
        random.uniform(-WORLD_BOUNDS, WORLD_BOUNDS),
        random.uniform(0.8, 3.0),
        random.uniform(-WORLD_BOUNDS, WORLD_BOUNDS),
    )


def raycast_targets(
    origin: pygame.Vector3,
    direction: pygame.Vector3,
    targets: List[Target],
) -> Tuple[Optional[Target], Optional[pygame.Vector3]]:
    closest_target = None
    closest_distance = float("inf")
    for target in targets:
        hit, distance = ray_aabb_intersection(origin, direction, target.position, CUBE_SIZE)
        if hit and distance < closest_distance:
            closest_distance = distance
            closest_target = target
    if closest_target is None:
        return None, None
    hit_point = origin + direction * closest_distance
    return closest_target, hit_point


def ray_aabb_intersection(
    origin: pygame.Vector3,
    direction: pygame.Vector3,
    center: pygame.Vector3,
    half_size: float,
) -> Tuple[bool, float]:
    min_bound = center - pygame.Vector3(half_size, half_size, half_size)
    max_bound = center + pygame.Vector3(half_size, half_size, half_size)

    tmin = -float("inf")
    tmax = float("inf")

    for axis in range(3):
        if abs(direction[axis]) < 1e-6:
            if origin[axis] < min_bound[axis] or origin[axis] > max_bound[axis]:
                return False, 0.0
        else:
            inv = 1.0 / direction[axis]
            t1 = (min_bound[axis] - origin[axis]) * inv
            t2 = (max_bound[axis] - origin[axis]) * inv
            t1, t2 = min(t1, t2), max(t1, t2)
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return False, 0.0

    if tmax < 0:
        return False, 0.0
    return True, max(tmin, 0.0)


def main() -> None:
    game = FPSGame()
    game.run()


if __name__ == "__main__":
    main()
