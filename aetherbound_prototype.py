#!/usr/bin/env python3
"""
Aetherbound: Echoes of the Void - Prototype
A strategy puzzle game where you possess objects to solve physics-based puzzles.

Controls:
- Mouse: Click to select an object to possess
- Left Click + Drag: Set trajectory and power for possessed object
- Right Click: Return to spirit form
- Space: Pause/Unpause
- R: Reset level
- ESC: Quit

Goal: Guide the blue orb to the green portal by possessing and launching objects.
"""

import pygame
import math
import random
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional, Tuple

# Initialize Pygame
pygame.init()

# Screen settings
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

# Colors (Mystical Dieselpunk Palette)
COLOR_VOID_BG = (15, 10, 30)  # Deep indigo/black
COLOR_SPIRIT = (100, 255, 255)  # Neon cyan
COLOR_SPIRIT_GLOW = (50, 150, 200)
COLOR_OBJECT_BRASS = (180, 140, 80)
COLOR_OBJECT_OBSIDIAN = (40, 35, 50)
COLOR_OBJECT_CRYSTAL = (80, 200, 220)
COLOR_PORTAL = (50, 255, 150)
COLOR_TRAJECTORY = (255, 100, 100)
COLOR_VECTOR = (255, 200, 50)
COLOR_TEXT = (200, 200, 220)
COLOR_UI_PANEL = (30, 25, 45)

# Physics constants
GRAVITY = 0.3
FRICTION = 0.98
BOUNCINESS = 0.7
MAX_POWER = 25


class ObjectType(Enum):
    HEAVY_BLOCK = "heavy"
    LIGHT_ORB = "light"
    FRAGILE_VESSEL = "fragile"
    GEAR = "gear"
    CRYSTAL = "crystal"


@dataclass
class GameObject:
    x: float
    y: float
    radius: float
    mass: float
    velocity_x: float
    velocity_y: float
    obj_type: ObjectType
    color: Tuple[int, int, int]
    is_possessed: bool = False
    health: float = 100.0
    rotation: float = 0.0
    
    def update(self):
        """Update position and apply physics"""
        if not self.is_possessed:
            # Apply gravity
            self.velocity_y += GRAVITY
            
            # Apply friction
            self.velocity_x *= FRICTION
            self.velocity_y *= FRICTION
            
            # Update position
            self.x += self.velocity_x
            self.y += self.velocity_y
            
            # Update rotation based on horizontal velocity
            self.rotation += self.velocity_x * 2
            
            # Boundary collisions
            if self.x - self.radius < 0:
                self.x = self.radius
                self.velocity_x = -self.velocity_x * BOUNCINESS
            elif self.x + self.radius > SCREEN_WIDTH:
                self.x = SCREEN_WIDTH - self.radius
                self.velocity_x = -self.velocity_x * BOUNCINESS
                
            if self.y - self.radius < 0:
                self.y = self.radius
                self.velocity_y = -self.velocity_y * BOUNCINESS
            elif self.y + self.radius > SCREEN_HEIGHT:
                self.y = SCREEN_HEIGHT - self.radius
                self.velocity_y = -self.velocity_y * BOUNCINESS
                
            # Floor collision
            floor_y = SCREEN_HEIGHT - 50
            if self.y + self.radius > floor_y:
                self.y = floor_y - self.radius
                self.velocity_y = -self.velocity_y * BOUNCINESS
                # Additional ground friction
                self.velocity_x *= 0.95
    
    def draw(self, screen, font):
        """Draw the object"""
        # Draw glow if possessed
        if self.is_possessed:
            glow_surf = pygame.Surface((int(self.radius * 4), int(self.radius * 4)), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*COLOR_SPIRIT_GLOW, 100), 
                             (int(self.radius * 2), int(self.radius * 2)), int(self.radius * 2))
            screen.blit(glow_surf, (int(self.x - self.radius * 2), int(self.y - self.radius * 2)))
        
        # Draw main body
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.radius))
        
        # Draw detail based on type
        if self.obj_type == ObjectType.HEAVY_BLOCK:
            # Draw square inside circle
            size = int(self.radius * 1.2)
            points = [
                (self.x - size/2, self.y - size/2),
                (self.x + size/2, self.y - size/2),
                (self.x + size/2, self.y + size/2),
                (self.x - size/2, self.y + size/2)
            ]
            pygame.draw.polygon(screen, (min(255, self.color[0]+30), min(255, self.color[1]+30), min(255, self.color[2]+30)), points)
        elif self.obj_type == ObjectType.GEAR:
            # Draw gear teeth
            num_teeth = 8
            for i in range(num_teeth):
                angle = self.rotation + (i * 2 * math.pi / num_teeth)
                tooth_x = self.x + math.cos(angle) * (self.radius + 5)
                tooth_y = self.y + math.sin(angle) * (self.radius + 5)
                pygame.draw.circle(screen, (min(255, self.color[0]+40), min(255, self.color[1]+40), min(255, self.color[2]+40)), 
                                 (int(tooth_x), int(tooth_y)), 4)
        elif self.obj_type == ObjectType.CRYSTAL:
            # Draw crystal facets
            for i in range(6):
                angle = self.rotation + (i * math.pi / 3)
                facet_x = self.x + math.cos(angle) * (self.radius * 0.6)
                facet_y = self.y + math.sin(angle) * (self.radius * 0.6)
                pygame.draw.line(screen, COLOR_SPIRIT, (self.x, self.y), (facet_x, facet_y), 2)
        
        # Draw possession indicator
        if self.is_possessed:
            pygame.draw.circle(screen, COLOR_SPIRIT, (int(self.x), int(self.y)), int(self.radius), 3)
            
        # Draw health bar for fragile objects
        if self.obj_type == ObjectType.FRAGILE_VESSEL and self.health < 100:
            bar_width = int(self.radius * 2)
            bar_height = 4
            health_pct = self.health / 100.0
            pygame.draw.rect(screen, (100, 100, 100), 
                           (self.x - bar_width/2, self.y - self.radius - 10, bar_width, bar_height))
            pygame.draw.rect(screen, (255, 100, 100) if health_pct < 0.3 else (100, 255, 100),
                           (self.x - bar_width/2, self.y - self.radius - 10, int(bar_width * health_pct), bar_height))


class Spirit:
    def __init__(self):
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT // 2
        self.target_x = self.x
        self.target_y = self.y
        self.is_possessing = False
        self.possessed_object: Optional[GameObject] = None
        self.ether_energy = 100
        self.max_ether = 100
        
    def update(self):
        """Move spirit towards target"""
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.sqrt(dx*dx + dy*dy)
        
        if dist > 5:
            self.x += dx * 0.1
            self.y += dy * 0.1
    
    def draw(self, screen):
        """Draw the spirit"""
        # Draw ethereal trail
        for i in range(5, 0, -1):
            alpha = 50 - i * 8
            size = int(15 + i * 3)
            trail_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(trail_surf, (*COLOR_SPIRIT_GLOW, alpha), (size, size), size)
            offset_x = self.x + (self.target_x - self.x) * (i / 10)
            offset_y = self.y + (self.target_y - self.y) * (i / 10)
            screen.blit(trail_surf, (int(offset_x - size), int(offset_y - size)))
        
        # Draw main spirit body
        pygame.draw.circle(screen, COLOR_SPIRIT, (int(self.x), int(self.y)), 15)
        pygame.draw.circle(screen, (255, 255, 255), (int(self.x), int(self.y)), 8)
        
        # Draw connection to possessed object
        if self.is_possessing and self.possessed_object:
            pygame.draw.line(screen, COLOR_SPIRIT, 
                           (int(self.x), int(self.y)), 
                           (int(self.possessed_object.x), int(self.possessed_object.y)), 
                           2)


class Portal:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.radius = 30
        self.activation_progress = 0.0
        
    def draw(self, screen):
        """Draw the portal with pulsing effect"""
        pulse = abs(math.sin(pygame.time.get_ticks() / 500.0)) * 10
        
        # Outer glow
        for i in range(3, 0, -1):
            alpha = 80 - i * 20
            size = int(self.radius + pulse + i * 10)
            glow_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*COLOR_PORTAL, alpha), (size, size), size)
            screen.blit(glow_surf, (int(self.x - size), int(self.y - size)))
        
        # Main portal
        pygame.draw.circle(screen, COLOR_PORTAL, (int(self.x), int(self.y)), int(self.radius))
        pygame.draw.circle(screen, (200, 255, 220), (int(self.x), int(self.y)), int(self.radius * 0.6))
        
        # Inner swirl
        swirl_angle = pygame.time.get_ticks() / 1000.0
        for i in range(4):
            angle = swirl_angle + (i * math.pi / 2)
            end_x = self.x + math.cos(angle) * self.radius * 0.8
            end_y = self.y + math.sin(angle) * self.radius * 0.8
            pygame.draw.line(screen, (255, 255, 255), (self.x, self.y), (end_x, end_y), 2)


class Level:
    def __init__(self, level_num: int):
        self.level_num = level_num
        self.objects: List[GameObject] = []
        self.portal: Optional[Portal] = None
        self.obstacles: List[Tuple[float, float, float, float]] = []  # x, y, width, height
        self.story_text = ""
        self.is_complete = False
        
        self.setup_level()
    
    def setup_level(self):
        """Setup level based on level number"""
        floor_y = SCREEN_HEIGHT - 50
        
        if self.level_num == 1:
            self.story_text = "Level 1: First Contact\nAwaken, spirit. Possess the orb and guide it to the portal."
            
            # Create simple setup
            self.objects.append(GameObject(
                x=200, y=floor_y - 100, radius=25, mass=1.0,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.LIGHT_ORB,
                color=COLOR_OBJECT_CRYSTAL
            ))
            
            # Add a heavy block as obstacle
            self.objects.append(GameObject(
                x=600, y=floor_y - 40, radius=35, mass=3.0,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.HEAVY_BLOCK,
                color=COLOR_OBJECT_BRASS
            ))
            
            self.portal = Portal(1000, floor_y - 30)
            
            # Add platform obstacle
            self.obstacles.append((400, floor_y - 150, 150, 20))
            
        elif self.level_num == 2:
            self.story_text = "Level 2: Chain Reaction\nUse the heavy block to break through barriers."
            
            # Light orb
            self.objects.append(GameObject(
                x=150, y=floor_y - 100, radius=20, mass=1.0,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.LIGHT_ORB,
                color=COLOR_OBJECT_CRYSTAL
            ))
            
            # Heavy block that can break barriers
            self.objects.append(GameObject(
                x=400, y=floor_y - 200, radius=40, mass=5.0,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.HEAVY_BLOCK,
                color=COLOR_OBJECT_OBSIDIAN
            ))
            
            # Fragile vessel
            self.objects.append(GameObject(
                x=700, y=floor_y - 80, radius=25, mass=0.8,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.FRAGILE_VESSEL,
                color=(200, 150, 180),
                health=50.0
            ))
            
            self.portal = Portal(1050, floor_y - 30)
            
            # Obstacles
            self.obstacles.append((500, floor_y - 120, 20, 120))  # Wall
            self.obstacles.append((800, floor_y - 150, 100, 20))  # Platform
            
        elif self.level_num == 3:
            self.story_text = "Level 3: The Gear Mechanism\nRotate gears to create pathways."
            
            # Multiple objects to chain
            self.objects.append(GameObject(
                x=100, y=200, radius=22, mass=1.2,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.LIGHT_ORB,
                color=COLOR_OBJECT_CRYSTAL
            ))
            
            # Gear
            self.objects.append(GameObject(
                x=400, y=floor_y - 50, radius=45, mass=4.0,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.GEAR,
                color=COLOR_OBJECT_BRASS
            ))
            
            # Crystal for bonus
            self.objects.append(GameObject(
                x=750, y=300, radius=20, mass=0.9,
                velocity_x=0, velocity_y=0,
                obj_type=ObjectType.CRYSTAL,
                color=COLOR_OBJECT_CRYSTAL
            ))
            
            self.portal = Portal(1100, floor_y - 30)
            
            # Complex obstacles
            self.obstacles.append((300, 400, 20, 200))
            self.obstacles.append((600, 250, 150, 20))
            self.obstacles.append((900, 450, 20, 150))
    
    def check_collisions(self):
        """Check collisions between objects"""
        for i, obj1 in enumerate(self.objects):
            for j, obj2 in enumerate(self.objects):
                if i >= j:
                    continue
                
                # Check circle collision
                dx = obj2.x - obj1.x
                dy = obj2.y - obj1.y
                dist = math.sqrt(dx*dx + dy*dy)
                min_dist = obj1.radius + obj2.radius
                
                if dist < min_dist and dist > 0:
                    # Elastic collision
                    nx = dx / dist
                    ny = dy / dist
                    
                    # Relative velocity
                    dvx = obj1.velocity_x - obj2.velocity_x
                    dvy = obj1.velocity_y - obj2.velocity_y
                    
                    # Dot product
                    dp = dvx * nx + dvy * ny
                    
                    # Don't resolve if moving apart
                    if dp > 0:
                        continue
                    
                    # Impulse
                    total_mass = obj1.mass + obj2.mass
                    impulse = (2 * dp) / total_mass
                    
                    obj1.velocity_x -= impulse * obj2.mass * nx
                    obj1.velocity_y -= impulse * obj2.mass * ny
                    obj2.velocity_x += impulse * obj1.mass * nx
                    obj2.velocity_y += impulse * obj1.mass * ny
                    
                    # Separate objects
                    overlap = min_dist - dist
                    separation_x = nx * overlap * 0.5
                    separation_y = ny * overlap * 0.5
                    
                    obj1.x -= separation_x
                    obj1.y -= separation_y
                    obj2.x += separation_x
                    obj2.y += separation_y
                    
                    # Damage fragile objects on high impact
                    impact_force = abs(dp) * 10
                    if obj1.obj_type == ObjectType.FRAGILE_VESSEL:
                        obj1.health -= impact_force
                    if obj2.obj_type == ObjectType.FRAGILE_VESSEL:
                        obj2.health -= impact_force
    
    def check_obstacle_collisions(self):
        """Check collisions with static obstacles"""
        floor_y = SCREEN_HEIGHT - 50
        
        for obj in self.objects:
            for obs in self.obstacles:
                obs_x, obs_y, obs_w, obs_h = obs
                
                # Simple AABB vs Circle collision
                closest_x = max(obs_x, min(obj.x, obs_x + obs_w))
                closest_y = max(obs_y, min(obj.y, obs_y + obs_h))
                
                dx = obj.x - closest_x
                dy = obj.y - closest_y
                dist = math.sqrt(dx*dx + dy*dy)
                
                if dist < obj.radius:
                    # Collision detected
                    if dist > 0:
                        nx = dx / dist
                        ny = dy / dist
                    else:
                        nx, ny = 0, -1
                    
                    # Push out
                    obj.x = closest_x + nx * obj.radius
                    obj.y = closest_y + ny * obj.radius
                    
                    # Reflect velocity
                    dot = obj.velocity_x * nx + obj.velocity_y * ny
                    obj.velocity_x -= 2 * dot * nx * BOUNCINESS
                    obj.velocity_y -= 2 * dot * ny * BOUNCINESS
    
    def check_portal_collision(self):
        """Check if any object reaches the portal"""
        if not self.portal:
            return False
        
        for obj in self.objects:
            dx = obj.x - self.portal.x
            dy = obj.y - self.portal.y
            dist = math.sqrt(dx*dx + dy*dy)
            
            if dist < self.portal.radius + obj.radius:
                self.portal.activation_progress += 0.02
                if self.portal.activation_progress >= 1.0:
                    self.is_complete = True
                    return True
        
        return False
    
    def update(self):
        """Update all level elements"""
        if self.is_complete:
            return
        
        # Update objects
        for obj in self.objects:
            obj.update()
        
        # Check collisions
        self.check_collisions()
        self.check_obstacle_collisions()
        self.check_portal_collision()
    
    def draw(self, screen, font):
        """Draw all level elements"""
        # Draw obstacles
        for obs in self.obstacles:
            pygame.draw.rect(screen, COLOR_OBJECT_OBSIDIAN, obs)
            pygame.draw.rect(screen, COLOR_OBJECT_BRASS, obs, 2)
        
        # Draw floor
        pygame.draw.rect(screen, COLOR_OBJECT_OBSIDIAN, (0, SCREEN_HEIGHT - 50, SCREEN_WIDTH, 50))
        pygame.draw.line(screen, COLOR_OBJECT_BRASS, (0, SCREEN_HEIGHT - 50), (SCREEN_WIDTH, SCREEN_HEIGHT - 50), 3)
        
        # Draw portal
        if self.portal:
            self.portal.draw(screen)
        
        # Draw objects
        for obj in self.objects:
            obj.draw(screen, font)
        
        # Draw story text at bottom
        text_surface = font.render(self.story_text, True, COLOR_TEXT)
        pygame.draw.rect(screen, COLOR_UI_PANEL, (10, SCREEN_HEIGHT - 40, text_surface.get_width() + 20, 35))
        screen.blit(text_surface, (20, SCREEN_HEIGHT - 35))


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Aetherbound: Echoes of the Void - Prototype")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.large_font = pygame.font.Font(None, 48)
        
        self.spirit = Spirit()
        self.current_level = 1
        self.level = Level(self.current_level)
        
        self.drag_start = None
        self.drag_current = None
        self.show_trajectory = False
        self.game_state = "playing"  # playing, paused, complete, level_transition
        
        self.ether_regeneration_rate = 0.1
    
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_SPACE:
                    self.game_state = "paused" if self.game_state == "playing" else "playing"
                elif event.key == pygame.K_r:
                    self.reset_level()
                elif event.key == pygame.K_n and self.level.is_complete:
                    self.next_level()
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mx, my = event.pos
                    
                    # Check if clicking on an object
                    for obj in self.level.objects:
                        dx = mx - obj.x
                        dy = my - obj.y
                        dist = math.sqrt(dx*dx + dy*dy)
                        
                        if dist < obj.radius:
                            # Possess this object
                            if self.spirit.possessed_object:
                                self.spirit.possessed_object.is_possessed = False
                            
                            self.spirit.possessed_object = obj
                            obj.is_possessed = True
                            self.spirit.is_possessing = True
                            self.spirit.ether_energy = max(0, self.spirit.ether_energy - 10)
                            break
                    
                    # Start drag for trajectory
                    if self.spirit.is_possessing and self.spirit.possessed_object:
                        self.drag_start = (mx, my)
                        self.drag_current = (mx, my)
                        self.show_trajectory = True
                
                elif event.button == 3:  # Right click
                    # Release possession
                    if self.spirit.possessed_object:
                        self.spirit.possessed_object.is_possessed = False
                        self.spirit.possessed_object = None
                        self.spirit.is_possessing = False
            
            if event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1 and self.show_trajectory and self.spirit.possessed_object:
                    # Launch the possessed object
                    if self.drag_start and self.drag_current:
                        dx = self.drag_start[0] - self.drag_current[0]
                        dy = self.drag_start[1] - self.drag_current[1]
                        
                        # Scale power
                        power_x = dx * 0.15
                        power_y = dy * 0.15
                        
                        # Clamp to max power
                        power_magnitude = math.sqrt(power_x*power_x + power_y*power_y)
                        if power_magnitude > MAX_POWER:
                            scale = MAX_POWER / power_magnitude
                            power_x *= scale
                            power_y *= scale
                        
                        # Apply to possessed object
                        self.spirit.possessed_object.velocity_x = power_x
                        self.spirit.possessed_object.velocity_y = power_y
                        
                        # Release possession after launch
                        self.spirit.possessed_object.is_possessed = False
                        self.spirit.possessed_object = None
                        self.spirit.is_possessing = False
                    
                    self.drag_start = None
                    self.drag_current = None
                    self.show_trajectory = False
            
            if event.type == pygame.MOUSEMOTION:
                if self.show_trajectory and self.drag_start:
                    self.drag_current = event.pos
                
                # Update spirit target position
                if not self.spirit.is_possessing:
                    self.spirit.target_x, self.spirit.target_y = event.pos
        
        return True
    
    def reset_level(self):
        """Reset current level"""
        self.level = Level(self.current_level)
        self.spirit = Spirit()
        self.game_state = "playing"
        self.show_trajectory = False
        self.drag_start = None
        self.drag_current = None
    
    def next_level(self):
        """Go to next level"""
        self.current_level += 1
        if self.current_level > 3:
            self.current_level = 1  # Loop back to first level
        self.reset_level()
    
    def draw_trajectory(self):
        """Draw trajectory prediction line"""
        if not self.show_trajectory or not self.drag_start or not self.drag_current:
            return
        
        if not self.spirit.possessed_object:
            return
        
        # Calculate trajectory
        dx = self.drag_start[0] - self.drag_current[0]
        dy = self.drag_start[1] - self.drag_current[1]
        
        power_x = dx * 0.15
        power_y = dy * 0.15
        
        # Clamp
        power_magnitude = math.sqrt(power_x*power_x + power_y*power_y)
        if power_magnitude > MAX_POWER:
            scale = MAX_POWER / power_magnitude
            power_x *= scale
            power_y *= scale
        
        # Simulate trajectory
        sim_x = self.spirit.possessed_object.x
        sim_y = self.spirit.possessed_object.y
        sim_vx = power_x
        sim_vy = power_y
        
        points = [(sim_x, sim_y)]
        
        for _ in range(50):
            sim_vy += GRAVITY
            sim_vx *= FRICTION
            sim_vy *= FRICTION
            sim_x += sim_vx
            sim_y += sim_vy
            
            # Check bounds
            if sim_x < 0 or sim_x > SCREEN_WIDTH or sim_y > SCREEN_HEIGHT - 50:
                break
            
            points.append((sim_x, sim_y))
        
        # Draw trajectory line
        if len(points) > 1:
            pygame.draw.lines(self.screen, COLOR_TRAJECTORY, False, points, 2)
            
            # Draw dots at intervals
            for i, point in enumerate(points[::5]):
                alpha = 255 - i * 20
                size = max(2, 6 - i // 5)
                pygame.draw.circle(self.screen, COLOR_TRAJECTORY, (int(point[0]), int(point[1])), size)
        
        # Draw power indicator
        power_text = f"Power: {min(100, int(power_magnitude * 4))}%"
        power_surface = self.font.render(power_text, True, COLOR_VECTOR)
        pygame.draw.circle(self.screen, COLOR_VECTOR, (int(self.drag_start[0]), int(self.drag_start[1])), 8)
        self.screen.blit(power_surface, (self.drag_start[0] + 15, self.drag_start[1] - 15))
    
    def draw_ui(self):
        """Draw UI elements"""
        # Draw ether energy bar
        ether_width = 200
        ether_height = 20
        ether_x = 20
        ether_y = 20
        
        pygame.draw.rect(self.screen, COLOR_UI_PANEL, (ether_x - 2, ether_y - 2, ether_width + 4, ether_height + 4))
        pygame.draw.rect(self.screen, (80, 80, 100), (ether_x, ether_y, ether_width, ether_height))
        
        ether_pct = self.spirit.ether_energy / self.spirit.max_ether
        ether_color = (100, 255, 255) if ether_pct > 0.3 else (255, 100, 100)
        pygame.draw.rect(self.screen, ether_color, (ether_x, ether_y, int(ether_width * ether_pct), ether_height))
        
        ether_text = self.font.render(f"Ether: {int(self.spirit.ether_energy)}%", True, COLOR_TEXT)
        self.screen.blit(ether_text, (ether_x + 10, ether_y + 2))
        
        # Draw instructions
        instructions = [
            "L-Click: Possess Object",
            "Drag: Aim & Power",
            "R-Click: Release",
            "Space: Pause | R: Reset | N: Next Level"
        ]
        
        for i, instruction in enumerate(instructions):
            text_surface = self.font.render(instruction, True, COLOR_TEXT)
            self.screen.blit(text_surface, (SCREEN_WIDTH - 250, 20 + i * 25))
        
        # Draw level indicator
        level_text = self.large_font.render(f"Level {self.current_level}", True, COLOR_SPIRIT)
        self.screen.blit(level_text, (SCREEN_WIDTH // 2 - level_text.get_width() // 2, 20))
        
        # Draw pause overlay
        if self.game_state == "paused":
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            self.screen.blit(overlay, (0, 0))
            
            pause_text = self.large_font.render("PAUSED", True, COLOR_SPIRIT)
            self.screen.blit(pause_text, (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, SCREEN_HEIGHT // 2))
        
        # Draw completion overlay
        if self.level.is_complete:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            
            complete_text = self.large_font.render("LEVEL COMPLETE!", True, COLOR_PORTAL)
            next_text = self.font.render("Press N for next level", True, COLOR_TEXT)
            
            self.screen.blit(complete_text, (SCREEN_WIDTH // 2 - complete_text.get_width() // 2, SCREEN_HEIGHT // 2 - 30))
            self.screen.blit(next_text, (SCREEN_WIDTH // 2 - next_text.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
    
    def update(self):
        """Update game state"""
        if self.game_state == "playing" and not self.level.is_complete:
            self.spirit.update()
            self.level.update()
            
            # Regenerate ether
            if not self.spirit.is_possessing:
                self.spirit.ether_energy = min(self.spirit.max_ether, 
                                              self.spirit.ether_energy + self.ether_regeneration_rate)
    
    def draw(self):
        """Draw everything"""
        # Clear screen with void background
        self.screen.fill(COLOR_VOID_BG)
        
        # Draw subtle grid pattern
        for x in range(0, SCREEN_WIDTH, 100):
            pygame.draw.line(self.screen, (25, 20, 40), (x, 0), (x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, 100):
            pygame.draw.line(self.screen, (25, 20, 40), (0, y), (SCREEN_WIDTH, y), 1)
        
        # Draw level
        self.level.draw(self.screen, self.font)
        
        # Draw spirit
        self.spirit.draw(self.screen)
        
        # Draw trajectory
        self.draw_trajectory()
        
        # Draw UI
        self.draw_ui()
        
        pygame.display.flip()
    
    def run(self):
        """Main game loop"""
        running = True
        
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()


if __name__ == "__main__":
    print("=" * 60)
    print("AETHERBOUND: ECHOES OF THE VOID - PROTOTYPE")
    print("=" * 60)
    print("\nWelcome, spirit. Your journey begins...")
    print("\nCONTROLS:")
    print("  - Left Click: Select object to possess")
    print("  - Drag mouse: Set trajectory and power")
    print("  - Release: Launch possessed object")
    print("  - Right Click: Release possession")
    print("  - Space: Pause/Unpause")
    print("  - R: Reset level")
    print("  - N: Next level (when complete)")
    print("  - ESC: Quit")
    print("\nGOAL: Guide objects to activate the green portal!")
    print("=" * 60)
    
    game = Game()
    game.run()
