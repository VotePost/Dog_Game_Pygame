import pygame
import os

def load_frames(path, num_frames):
    sheet = pygame.image.load(path).convert_alpha()
    sw, sh = sheet.get_width(), sheet.get_height()
    fw = sw // num_frames
    fh = sh
    frames = []
    for i in range(num_frames):
        frame = pygame.Surface((fw, fh), pygame.SRCALPHA)
        frame.blit(sheet, (0, 0), (i * fw, 0, fw, fh))
        frame = frame.convert_alpha()
        frames.append(frame)
    return frames, fw, fh

class Dog():
    def can_jump(self):
        # Only allow jump if not already jumping (on ground/platform)
        return not self.is_jumping

    def jump(self):
        if self.can_jump():
            self.is_jumping = True
            self.jump_velocity = -self.jump_strength
    def update_velocity(self):
        keys = pygame.key.get_pressed()
        # Acceleration-based movement with speed cap
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.right = False
            self.x_vel -= self.acc
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.right = True
            self.x_vel += self.acc
        
        # Cap the maximum speed
        self.x_vel = max(-self.max_speed, min(self.max_speed, self.x_vel))
        
        # Apply friction when no input
        if not (keys[pygame.K_LEFT] or keys[pygame.K_a] or keys[pygame.K_RIGHT] or keys[pygame.K_d]):
            self.x_vel *= 0.89  # Increased friction (was 0.9)
            if abs(self.x_vel) < 0.1:
                self.x_vel = 0


    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.x_vel = 0
        self.y_vel = 0
        self.acc = 0.2
        self.max_speed = 4
        self.right = True
        # Load idle frames
        script_dir = os.path.dirname(__file__)
        idle_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', '1 Dog', 'Idle.png')
        idle_frames, frame_width, frame_height = load_frames(idle_path, 4)
        self.idle_frames = idle_frames
        self.original_width = frame_width
        self.original_height = frame_height
        # Load walk frames
        walk_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', '1 Dog', 'Walk.png')
        walk_frames, _, _ = load_frames(walk_path, 6)
        self.walk_frames = walk_frames
        # Load attack frames
        attack_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', '1 Dog', 'Attack.png')
        attack_frames, _, _ = load_frames(attack_path, 4)
        self.attack_frames = attack_frames
        # Airborne frame (use first walk frame as placeholder)
        self.airborne_frame = self.walk_frames[0]

        # Animation state
        self.state = 'idle'  # 'idle', 'walk', 'attack', 'death', 'airborne'
        self.attack_animating = False
        self.current_frame = 0
        self.frame_timer = 0
        self.frame_delay = 150  # milliseconds between frames
        self.facing_left = False  # Track which direction the dog is facing
        self.scale_factor = 1.0
        self.is_enemy = False
        self.hitbox = pygame.Rect(self.x, self.y, frame_width, frame_height)
        self.health = 100
        self.max_health = 100
        # Jumping
        self.is_jumping = False
        self.jump_velocity = 0
        self.gravity = 1.3  # Reduced slightly from 1.5 for better jump feel
        self.jump_strength = 20  # Increased from 18 for higher jumps
        self.ground_y = y  # Initial ground position
    
    def set_facing(self, facing_left):
        """Set which direction the dog is facing"""
        self.facing_left = facing_left
    
    def scale(self, scale_factor):
        """Scale the dog sprite"""
        self.scale_factor = max(0.1, scale_factor)
        # Update hitbox size when scaling
        scaled_width = int(self.original_width * self.scale_factor)
        scaled_height = int(self.original_height * self.scale_factor)
        self.hitbox.width = scaled_width
        self.hitbox.height = scaled_height

    # def invert_colors(self):
    #     """Invert RGB colors on all idle frames (preserve alpha)."""
    #     for i in range(len(self.idle_frames)):
    #         frame = self.idle_frames[i]
    #         w, h = frame.get_width(), frame.get_height()
    #         # Create a copy to avoid modifying while iterating pixels
    #         new_frame = pygame.Surface((w, h), pygame.SRCALPHA)
    #         for yy in range(h):
    #             for xx in range(w):
    #                 r, g, b, a = frame.get_at((xx, yy))
    #                 new_frame.set_at((xx, yy), (255 - r, 255 - g, 255 - b, a))
    #         self.idle_frames[i] = new_frame
    
    def update(self, clock, window_size=None, platforms=None):
        self.x += self.x_vel
        # Handle jumping and gravity
        if self.is_jumping:
            self.y += self.jump_velocity
            self.jump_velocity += self.gravity
        else:
            self.y += self.y_vel

        # Platform collision (side-view platformer)
        on_ground = False
        if platforms:
            scaled_w = int(self.original_width * self.scale_factor)
            scaled_h = int(self.original_height * self.scale_factor)
            player_rect = pygame.Rect(self.x, self.y, scaled_w, scaled_h)
            # Only the top 2 pixels of each platform are solid
            support_height = 2
            feet_rect = pygame.Rect(self.x, self.y + scaled_h, scaled_w, support_height)
            supported = False
            for plat in platforms:
                plat_top = pygame.Rect(plat.x, plat.y, plat.width, support_height)
                if feet_rect.colliderect(plat_top):
                    supported = True
                    break
            if supported:
                self.is_jumping = False
                on_ground = True
            else:
                self.is_jumping = True
            # Now check for landing on a platform (only top surface)
            for plat in platforms:
                plat_top = pygame.Rect(plat.x, plat.y, plat.width, support_height)
                if (player_rect.colliderect(plat_top)
                    and self.jump_velocity >= 0
                    and self.y + scaled_h - self.jump_velocity <= plat.y + support_height):
                    self.y = plat.y - scaled_h
                    self.is_jumping = False
                    self.jump_velocity = 0
                    on_ground = True
        # Clamp to window bounds if provided
        if window_size:
            w, h = window_size
            scaled_w = int(self.original_width * self.scale_factor)
            scaled_h = int(self.original_height * self.scale_factor)
            # Clamp x to the level width, not just the screen width
            level_width = None
            if hasattr(self, 'level_width') and self.level_width:
                level_width = self.level_width
            elif hasattr(self, 'tile_size') and hasattr(self, 'level_cols'):
                level_width = self.tile_size[0] * self.level_cols
            # Fallback: use a large value if not set
            if not level_width:
                level_width = 1920  # fallback, should be set by Game
            self.x = max(0, min(self.x, level_width - scaled_w))
            self.y = max(0, min(self.y, h - scaled_h))  # Prevent going above the top
            # If no platforms, treat bottom as ground
            if not platforms:
                if self.y >= h - scaled_h:
                    self.y = h - scaled_h
                    self.is_jumping = False
                    self.jump_velocity = 0
                    on_ground = True
            else:
                # Prevent falling below window
                if self.y > h:
                    self.y = h - scaled_h
                    self.is_jumping = False
                    self.jump_velocity = 0
                    on_ground = True

        self.ground_y = self.y if on_ground else self.ground_y

        self.frame_timer += clock.get_time()
        prev_state = self.state
        # Determine state for player (Dog)
        if self.state != 'attack':
            if not on_ground:
                self.state = 'airborne'
            elif self.x_vel != 0:
                self.state = 'walk'
            else:
                self.state = 'idle'
        # Reset frame if state changed
        if self.state != prev_state:
            self.current_frame = 0
        # Animation frame update
        if self.state == 'attack':
            if self.frame_timer >= self.frame_delay:
                self.frame_timer = 0
                self.current_frame += 1
                if self.current_frame >= len(self.attack_frames):
                    self.current_frame = 0
                    self.state = 'idle'
        elif self.state == 'walk':
            if self.frame_timer >= self.frame_delay:
                self.frame_timer = 0
                self.current_frame = (self.current_frame + 1) % len(self.walk_frames)
        elif self.state == 'airborne':
            if self.frame_timer >= self.frame_delay:
                self.frame_timer = 0
                self.current_frame = (self.current_frame + 1) % len(self.walk_frames)
        elif self.state == 'idle':
            if self.frame_timer >= self.frame_delay:
                self.frame_timer = 0
                self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
        # Clamp current_frame to valid range
        if self.state == 'attack':
            self.current_frame = self.current_frame % len(self.attack_frames)
        elif self.state == 'walk' or self.state == 'airborne':
            self.current_frame = self.current_frame % len(self.walk_frames)
        elif self.state == 'idle':
            self.current_frame = self.current_frame % len(self.idle_frames)

        # Update hitbox size and position to match scaled sprite
        scaled_w = int(self.original_width * self.scale_factor)
        scaled_h = int(self.original_height * self.scale_factor)
        self.hitbox.width = scaled_w
        self.hitbox.height = scaled_h
        self.hitbox.x = int(self.x)
        self.hitbox.y = int(self.y)

    def attack(self):
        if self.state != 'attack':
            self.state = 'attack'
            self.current_frame = 0
            self.attack_damage = 20  # Set attack damage
            self.has_dealt_damage = False  # Track if damage has been dealt this attack
    def get_rect(self):
        """Get the current hitbox rectangle"""
        return self.hitbox
    
    def draw(self, window, camera_x=0):
        """Draw the dog sprite with camera offset"""
        if self.state == 'attack':
            current_surface = self.attack_frames[self.current_frame]
        elif self.state == 'walk' or self.state == 'airborne':
            current_surface = self.walk_frames[self.current_frame]
        else:
            current_surface = self.idle_frames[self.current_frame]
        # Flip the sprite if facing left (use self.right for direction)
        if not self.right:
            current_surface = pygame.transform.flip(current_surface, True, False)
        # Calculate scaled dimensions maintaining aspect ratio
        scaled_width = int(self.original_width * self.scale_factor)
        scaled_height = int(self.original_height * self.scale_factor)
        scaled_surface = pygame.transform.scale(current_surface, (scaled_width, scaled_height))
        window.blit(scaled_surface, (self.x - camera_x, self.y))

class Enemy():
    """Base Enemy class with common enemy behavior"""
    def __init__(self, x, y, sprite_folder, enemy_type="enemy"):
        self.x = x
        self.y = y
        self.x_vel = 0
        self.y_vel = 0
        self.right = True
        self.enemy_type = enemy_type
        
        # Load frames from the specified folder
        script_dir = os.path.dirname(__file__)
        
        # Load idle frames
        idle_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', sprite_folder, 'Idle.png')
        idle_frames, frame_width, frame_height = load_frames(idle_path, 4)
        self.idle_frames = idle_frames
        self.original_width = frame_width
        self.original_height = frame_height
        
        # Load walk frames
        walk_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', sprite_folder, 'Walk.png')
        walk_frames, walk_frame_width, _ = load_frames(walk_path, 6)
        self.walk_frames = walk_frames
        print(f"{enemy_type} walk frames loaded: {len(self.walk_frames)}, walk_frame_width: {walk_frame_width}")
            
        # Load attack frames
        attack_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', sprite_folder, 'Attack.png')
        attack_frames, _, _ = load_frames(attack_path, 4)
        self.attack_frames = attack_frames
        
        # Load death frames
        death_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', sprite_folder, 'Death.png')
        death_frames, _, _ = load_frames(death_path, 4)
        self.death_frames = death_frames
        
        # Load hurt frames
        hurt_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', sprite_folder, 'Hurt.png')
        hurt_frames, _, _ = load_frames(hurt_path, 2)
        self.hurt_frames = hurt_frames

        # Animation state
        self.state = 'idle'  # 'idle', 'walk', 'attack', 'death', 'hurt'
        self.current_frame = 0
        self.frame_timer = 0
        self.frame_delay = 150  # milliseconds between frames
        self.scale_factor = 1.0
        self.is_enemy = True
        self.hitbox = pygame.Rect(self.x, self.y, frame_width, frame_height)
        self.health = 100
        self.max_health = 100
        self.enemy_speed = 3
        
        # Hurt state timing
        self.hurt_timer = 0
        self.hurt_duration = 300  # milliseconds to stay in hurt state
        
        # Invert colors for enemy appearance
        # self.invert_all_frames()

    # def invert_all_frames(self):
    #     """Invert RGB colors on all frames to make enemies look different"""
    #     frame_sets = [self.idle_frames, self.walk_frames, self.attack_frames, 
    #                  self.death_frames, self.hurt_frames]
        
    #     for frame_set in frame_sets:
    #         for i in range(len(frame_set)):
    #             frame = frame_set[i]
    #             w, h = frame.get_width(), frame.get_height()
    #             new_frame = pygame.Surface((w, h), pygame.SRCALPHA)
    #             for yy in range(h):
    #                 for xx in range(w):
    #                     r, g, b, a = frame.get_at((xx, yy))
    #                     new_frame.set_at((xx, yy), (255 - r, 255 - g, 255 - b, a))
    #             frame_set[i] = new_frame

    def take_damage(self, damage):
        """Take damage and enter hurt state"""
        if self.health > 0 and self.state != 'death':
            self.health -= damage
            if self.health > 0:
                self.state = 'hurt'
                self.current_frame = 0
                self.hurt_timer = 0
            print(f"{self.enemy_type} takes {damage} damage! Health: {self.health}")

    def update(self, clock, window_size=None, platforms=None):
        import random
        prev_state = self.state
        if self.health <= 0:
            self.state = 'death'
            # Only reset frame if animation state (not direction) changes
            # Animation states: 'walk', 'idle', 'airborne', 'attack', 'death', 'hurt'
            animation_states = ['walk', 'idle', 'airborne', 'attack', 'death', 'hurt']
            if self.state != prev_state and (self.state in animation_states and prev_state in animation_states):
                self.current_frame = 0
            # Only update death animation frame
            self.frame_timer += clock.get_time()
            if self.frame_timer >= self.frame_delay and self.current_frame < len(self.death_frames) - 1:
                self.frame_timer = 0
                self.current_frame += 1
        elif self.state == 'hurt':
            # Handle hurt state timing
            self.hurt_timer += clock.get_time()
            self.frame_timer += clock.get_time()
            # Animate hurt frames
            if self.frame_timer >= self.frame_delay:
                self.frame_timer = 0
                self.current_frame = (self.current_frame + 1) % len(self.hurt_frames)
            # Exit hurt state after duration
            if self.hurt_timer >= self.hurt_duration:
                self.state = 'idle'
                self.current_frame = 0
        else:
            # Platformer Goomba logic: walk left/right, fall with gravity, land on platforms
            # Choose direction randomly if stopped or at edge
            if not hasattr(self, 'goomba_dir'):
                self.goomba_dir = random.choice([-1, 1])
            if not hasattr(self, 'is_jumping'):
                self.is_jumping = False
            if not hasattr(self, 'jump_velocity'):
                self.jump_velocity = 0
            if not hasattr(self, 'gravity'):
                self.gravity = 1.2
            # Only change direction if at edge or randomly
            if random.randint(0, 120) == 0:
                self.goomba_dir *= -1
            self.x_vel = self.goomba_dir * self.enemy_speed
            # Update facing direction for flipping
            if self.x_vel > 0:
                self.right = True
            elif self.x_vel < 0:
                self.right = False
            # Gravity
            if self.is_jumping:
                self.y += self.jump_velocity
                self.jump_velocity += self.gravity
            else:
                self.y += 0
            self.x += self.x_vel
            # Platform collision (improved, like Dog)
            on_ground = False
            if platforms:
                scaled_w = int(self.original_width * self.scale_factor)
                scaled_h = int(self.original_height * self.scale_factor)
                enemy_rect = pygame.Rect(self.x, self.y, scaled_w, scaled_h)
                support_height = 2
                feet_rect = pygame.Rect(self.x, self.y + scaled_h, scaled_w, support_height)
                supported = False
                for plat in platforms:
                    plat_top = pygame.Rect(plat.x, plat.y, plat.width, support_height)
                    if feet_rect.colliderect(plat_top):
                        supported = True
                        break
                if supported:
                    self.is_jumping = False
                    on_ground = True
                else:
                    self.is_jumping = True
                # Now check for landing on a platform (only top surface)
                for plat in platforms:
                    plat_top = pygame.Rect(plat.x, plat.y, plat.width, support_height)
                    if (enemy_rect.colliderect(plat_top)
                        and self.jump_velocity >= 0
                        and self.y + scaled_h - self.jump_velocity <= plat.y + support_height):
                        self.y = plat.y - scaled_h
                        self.is_jumping = False
                        self.jump_velocity = 0
                        on_ground = True
                # Edge detection: if about to walk off, turn around
                feet_x = self.x + (scaled_w if self.goomba_dir > 0 else -1)
                feet_y = self.y + scaled_h + 1
                feet_rect = pygame.Rect(feet_x, feet_y, 2, 2)
                supported = False
                for plat in platforms:
                    plat_top = pygame.Rect(plat.x, plat.y, plat.width, support_height)
                    if plat_top.colliderect(feet_rect):
                        supported = True
                        break
                if not supported and on_ground:
                    self.goomba_dir *= -1
                    self.x_vel = self.goomba_dir * self.enemy_speed
            # If not on ground, fall
            if not on_ground:
                self.is_jumping = True
            # Don't clamp enemies to window bounds - let them exist across the full level!
            # Only prevent falling through the bottom of the level
            if window_size:
                w, h = window_size
                scaled_h = int(self.original_height * self.scale_factor)
                if self.y > h:
                    self.y = h - scaled_h
                    self.is_jumping = False
                    self.jump_velocity = 0
            # Animation state
            if abs(self.x_vel) > 0 and on_ground:
                self.state = 'walk'
            elif not on_ground:
                self.state = 'airborne'
            else:
                self.state = 'idle'
            # Reset frame if state changed
            if self.state != prev_state:
                self.current_frame = 0
            # Animation frame update
            self.frame_timer += clock.get_time()
            # Use same frame timing logic as Dog
            if self.state == 'walk':
                if self.frame_timer >= self.frame_delay:
                    self.frame_timer = 0
                    self.current_frame = (self.current_frame + 1) % len(self.walk_frames)
            elif self.state == 'airborne':
                if self.frame_timer >= self.frame_delay:
                    self.frame_timer = 0
                    self.current_frame = (self.current_frame + 1) % len(self.walk_frames)
            elif self.state == 'idle':
                if self.frame_timer >= self.frame_delay:
                    self.frame_timer = 0
                    self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
        # Update hitbox
        scaled_w = int(self.original_width * self.scale_factor)
        scaled_h = int(self.original_height * self.scale_factor)
        self.hitbox.width = scaled_w
        self.hitbox.height = scaled_h
        self.hitbox.x = int(self.x)
        self.hitbox.y = int(self.y)

    def draw(self, window, camera_x=0):
        if self.state == 'death':
            current_surface = self.death_frames[self.current_frame % len(self.death_frames)]
        elif self.state == 'hurt':
            current_surface = self.hurt_frames[self.current_frame % len(self.hurt_frames)]
        elif self.state == 'attack':
            current_surface = self.attack_frames[self.current_frame % len(self.attack_frames)]
        elif self.state == 'walk' or self.state == 'airborne':
            current_surface = self.walk_frames[self.current_frame % len(self.walk_frames)]
        else:
            current_surface = self.idle_frames[self.current_frame % len(self.idle_frames)]

        # Flip sprite if moving left
        if not self.right:
            current_surface = pygame.transform.flip(current_surface, True, False)

        scaled_width = int(self.original_width * self.scale_factor)
        scaled_height = int(self.original_height * self.scale_factor)
        scaled_surface = pygame.transform.scale(current_surface, (scaled_width, scaled_height))
        window.blit(scaled_surface, (self.x - camera_x, self.y))

        # DEBUG: Draw current state and frame index above the enemy
        try:
            font = pygame.font.Font(None, 24)
            debug_text = f"{self.state} [{self.current_frame}]"
            text_surf = font.render(debug_text, True, (255,0,0))
            text_x = self.x - camera_x + scaled_width//2 - text_surf.get_width()//2
            # Place debug text just above the enemy sprite, below the health bar
            text_y = self.y - 8  # 8 pixels above the sprite's top
            if text_y < 0:
                text_y = 0
            window.blit(text_surf, (text_x, text_y))
        except Exception as e:
            pass
    
    def get_rect(self):
        return self.hitbox

class EnemyCat(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, '3 Cat', "Cat")
        self.enemy_speed = 0.5  # Make cat very slow for testing
        self.frame_delay = 40   # Make animation very fast for testing
        # Reload walk frames with correct frame count (6)
        script_dir = os.path.dirname(__file__)
        walk_path = os.path.join(script_dir, 'Free Street Animal Pixel Art', '3 Cat', 'Walk.png')
        walk_frames, _, _ = load_frames(walk_path, 6)
        self.walk_frames = walk_frames
        print(f"Cat walk frames loaded: {len(self.walk_frames)}")

class EnemyDog(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, '1 Dog', "Dog")
        self.enemy_speed = 3  # Dogs are normal speed

def draw_health_bar(surface, x, y, width, height, current, maximum, label=None, hp_text=None, bar_color=(120,220,120), border_color=(80,80,80), bg_color=(60,30,30), font=None):
    """Draws a stylized health bar with angled ends, label, and HP text."""
    import pygame
    # Angled polygon points for border
    angle = height // 2
    points = [
        (x + angle, y),
        (x + width - angle, y),
        (x + width, y + height // 2),
        (x + width - angle, y + height),
        (x + angle, y + height),
        (x, y + height // 2)
    ]
    # Draw background
    pygame.draw.polygon(surface, bg_color, points)
    # Draw filled health
    fill_ratio = max(0, min(1, current / maximum))
    fill_w = int((width - 2*angle) * fill_ratio)
    fill_points = [
        (x + angle, y + 2),
        (x + angle + fill_w, y + 2),
        (x + angle + fill_w + angle if fill_w > 0 else x + angle, y + height // 2),
        (x + angle + fill_w, y + height - 2),
        (x + angle, y + height - 2),
        (x + 2, y + height // 2)
    ]
    if fill_w > 0:
        pygame.draw.polygon(surface, bar_color, fill_points)
    # Draw border
    pygame.draw.polygon(surface, border_color, points, 2)
    # Draw label (left)
    if label and font:
        label_surf = font.render(label, True, (200,200,200))
        surface.blit(label_surf, (x - label_surf.get_width() - 8, y + height//2 - label_surf.get_height()//2))
    # Draw HP text (right)
    if hp_text and font:
        hp_surf = font.render(hp_text, True, (220,220,180))
        surface.blit(hp_surf, (x + width + 10, y + height//2 - hp_surf.get_height()//2))


# --- Tile-based Level System ---
class Level:
    def __init__(self, world_data, tile_images, tile_size, offset=(0,0)):
        self.world_data = world_data
        self.tile_images = tile_images  # dict: {tile_id: image}
        self.tile_size = tile_size
        self.offset = offset
        self.tiles = []  # List of (rect, image)
        self.platforms = []  # List of pygame.Rect for collision
        self.load_tiles()

    def load_tiles(self):
        self.tiles.clear()
        self.platforms.clear()
        for r, row in enumerate(self.world_data):
            for c, tile_id in enumerate(row):
                if tile_id != 0:
                    x = c * self.tile_size[0] + self.offset[0]
                    y = r * self.tile_size[1] + self.offset[1]
                    rect = pygame.Rect(x, y, self.tile_size[0], self.tile_size[1])
                    img = self.tile_images.get(tile_id)
                    self.tiles.append((rect, img))
                    # For collision, treat tile_id==1 as solid platform
                    if tile_id == 1:
                        self.platforms.append(rect)

    def draw(self, surface, camera_x=0, show_platforms=False):
        # FIRST: Draw dirt background layer that extends behind platforms
        # This creates a uniform ground appearance without gaps
        if len(self.world_data) >= 7:  # Make sure we have row 6
            # Use a more natural earth tone that blends better with the background
            dirt_color = (85, 65, 45)  # Darker, more natural brown
            row5_y = 5 * self.tile_size[1] + self.offset[1]  # Row 5 platforms level
            
            # Fill behind row 5 platforms and extend down to create seamless ground
            for c in range(len(self.world_data[0])):  # For each column
                dirt_x = c * self.tile_size[0] + self.offset[0] - camera_x
                dirt_y = row5_y  # Start at row 5 level (behind platforms)
                dirt_width = self.tile_size[0]
                
                # Create a gradient effect that extends from row 5 down
                # This fills any gaps and creates uniform ground appearance
                total_height = self.tile_size[1] * 2  # 2 tiles tall total
                gradient_steps = 6
                step_height = total_height // gradient_steps
                
                for step in range(gradient_steps):
                    # Gradually lighten the color as we go down
                    r, g, b = dirt_color
                    factor = 1.0 + (step * 0.12)  # Lighten by 12% per step
                    step_color = (min(255, int(r * factor)), 
                                min(255, int(g * factor)), 
                                min(255, int(b * factor)))
                    
                    step_y = dirt_y + (step * step_height)
                    pygame.draw.rect(surface, step_color, (dirt_x, step_y, dirt_width, step_height))

        # THEN: Draw tiles (platforms will render on top of dirt background)
        for i, (rect, img) in enumerate(self.tiles):
            # Calculate which row this tile is in
            tile_row = (rect.y - self.offset[1]) // self.tile_size[1]
            
            # Skip drawing bottom row platforms (row 6) - they still exist for collision!
            if tile_row == 6:  # Bottom row - skip drawing but keep collision
                continue
                
            draw_rect = rect.move(-camera_x, 0)
            if img:
                surface.blit(img, draw_rect)
        # # Draw platform collision rects in red if show_platforms is True
        # if show_platforms:
        #     for plat in self.platforms:
        #         draw_rect = plat.move(-camera_x, 0)
        #         pygame.draw.rect(surface, (255, 0, 0), draw_rect, 2)  # red outline
        #fix platform gap at bottom left bug


class Game():


    def __init__(self):
        pygame.init()
        # --- Level system setup ---
        self.SCREEN_W = 1000  # Wider for platformer (was 700)
        self.SCREEN_H = 600   # Less tall (was 700) 
        self.window = pygame.display.set_mode((self.SCREEN_W, self.SCREEN_H))
        pygame.display.set_caption("Dog Game")
        self.clock = pygame.time.Clock()

        # Example world data for level 1 (can add more levels as needed)
        # Redesigned level with proper gaps and more reasonable jumps
        # Legend: 1 = platform, 0 = empty space
        # 7 rows, 50 columns with strategic gaps for lava
        self.levels_data = [
            [
                # Row 0: Top ceiling with gaps
                [1,1,1,1,1,1,0,0,0,1,1,1,0,0,0,1,1,1,1,1,0,0,0,0,1,1,1,1,1,0,0,0,1,1,1,0,0,0,1,1,1,1,1,1,1,1,1,1,1,1],
                # Row 1: Upper platforms - moderate jumping challenges
                [1,0,0,0,0,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
                # Row 2: Mid platforms - strategic bridges
                [1,0,0,1,1,1,0,0,0,0,0,1,1,1,1,1,0,0,0,1,1,1,1,0,0,0,1,1,1,1,0,0,0,0,1,1,1,1,0,0,0,1,1,1,1,0,0,0,0,1],
                # Row 3: Enemy platforms with better spacing
                [1,0,0,0,0,1,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,1,1,0,1,1,0,0,0,1,0,0,1,1,0,0,0,1,0,0,1,0,0,0,1,1,0,0,0,1],
                # Row 4: Lower walkways - approach to main level
                [1,0,1,0,0,1,1,0,0,1,1,1,0,0,0,0,0,1,1,1,0,0,1,1,1,1,1,0,0,1,1,0,0,1,1,1,0,1,1,1,1,1,0,0,1,1,1,0,0,1],
                # Row 5: Main walkway with GAPS for lava (this is the key level!)
                [1,1,1,1,1,1,1,1,1,1,0,0,0,1,1,1,1,1,1,1,1,1,1,1,1,0,0,0,0,1,1,1,1,1,1,1,1,1,0,0,0,1,1,1,1,1,1,1,1,1],
                # Row 6: Ground level - solid foundation
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            ],
        ]
        # Camera x offset (in pixels)
        self.camera_x = 0
        self.current_level_idx = 0

        # Load tile images (add more tile types as needed)
        script_dir = os.path.dirname(__file__)
        # Use grasslong.png from brackeys_platformer_assets for platforms
        grass_path = os.path.join(
            script_dir,
            '..', '..', 'brackeys_platformer_assets', 'brackeys_platformer_assets', 'sprites', 'grasslong.png'
        )
        if os.path.exists(grass_path):
            grass_img = pygame.image.load(grass_path).convert_alpha()
        else:
            grass_img = None
    # Use a fixed tile size for consistent scaling
        TILE_W = 48
        TILE_H = 48
        self.tile_size = (TILE_W, TILE_H)
        # Platform image is 32x9px, so scale to fit tile width and keep height proportional
        platform_img = None
        if grass_img:
            # Scale width to TILE_W, keep height at least 18px for visibility
            platform_img = pygame.transform.scale(grass_img, (TILE_W, max(18, int(9 * TILE_W / 32))))
            # Create a transparent tile-sized surface and blit the platform at the top, centered horizontally
            tile_surface = pygame.Surface((TILE_W, TILE_H), pygame.SRCALPHA)
            x_offset = 0
            y_offset = 0  # align to top
            tile_surface.blit(platform_img, (x_offset, y_offset))
            platform_img = tile_surface
        self.tile_images = {1: platform_img}

        # Create Level object with vertical offset to center gameplay
        level_offset_y = 100  # Push level down to center in window
        self.level = Level(self.levels_data[self.current_level_idx], self.tile_images, self.tile_size, offset=(0, level_offset_y))

        # Player and enemy spawn positions (spawn above first open tile)
        def find_spawn(world_data, tile_size, col=2):
            # Find the first empty tile in the given column from the top
            for row in range(len(world_data)):
                if world_data[row][col] == 0 and (row == len(world_data)-1 or world_data[row+1][col] == 1):
                    x = col * tile_size[0]
                    y = row * tile_size[1] + level_offset_y - 10  # Add level offset
                    return x, y
            return col * tile_size[0], tile_size[1] + level_offset_y  # fallback with offset

        px, py = find_spawn(self.levels_data[0], self.tile_size, col=2)
        self.player = Dog(px, py)
        # Set level width for player clamping
        self.player.level_width = len(self.levels_data[0][0]) * self.tile_size[0]
        
        # Progressive enemy placement - spread more evenly across the 50-column level
        self.enemies = []
        # Level has 50 columns (0-49), so let's use: 5, 12, 20, 28, 36, 43, 48
        enemy_positions = [
            5,   # Very early tutorial enemy (weak)
            12,  # Early challenge (weak-medium)  
            20,  # Mid-level after first lava gap (medium)
            28,  # Mid-late before second gap (medium-hard)
            36,  # After second gap (hard)
            43,  # Near end challenge (very hard)
            48   # Final boss at the very end (very hard)
        ]
        
        print(f"Level has {len(self.levels_data[0][0])} columns")  # Debug print
        print(f"Tile width: {TILE_W}px, Total level width: {len(self.levels_data[0][0]) * TILE_W}px")  # Debug print
        print(f"Screen width: {self.SCREEN_W}px, so level is {(len(self.levels_data[0][0]) * TILE_W) / self.SCREEN_W:.1f} screen widths")
        
        # Since the level is much wider than expected, let's spread enemies across the ACTUAL width
        # If you can move 2 screen widths beyond column 48, the level must be much larger
        level_columns = len(self.levels_data[0][0])
        
        # Progressive enemy placement - spread across the FULL actual level width
        self.enemies = []
        enemy_positions = [
            8,                          # Very early tutorial enemy (weak)
            int(level_columns * 0.2),   # 20% through level (early challenge)  
            int(level_columns * 0.35),  # 35% through level (after first lava gap)
            int(level_columns * 0.5),   # 50% through level (mid-level)
            int(level_columns * 0.65),  # 65% through level (late challenge)
            int(level_columns * 0.8),   # 80% through level (very hard)
            int(level_columns * 0.95)   # 95% through level (final boss at actual end)
        ]
        
        for i, spawn_col in enumerate(enemy_positions):
            print(f"Trying to spawn enemy {i} at column {spawn_col} ({spawn_col/level_columns*100:.1f}% through level)")  # Debug print
            if spawn_col < level_columns - 1:  # Leave 1 column buffer
                ex, ey = find_spawn(self.levels_data[0], self.tile_size, col=spawn_col)
                enemy = EnemyCat(ex, ey)
                
                # Progressive difficulty scaling
                if i == 0:  # Tutorial enemy
                    enemy.enemy_speed = 0.8
                    enemy.health = 60
                    enemy.max_health = 60
                elif i <= 2:  # Early-mid enemies
                    enemy.enemy_speed = 1.2
                    enemy.health = 80
                    enemy.max_health = 80
                elif i <= 4:  # Mid-late enemies
                    enemy.enemy_speed = 1.6
                    enemy.health = 100
                    enemy.max_health = 100
                else:  # Final enemies
                    enemy.enemy_speed = 2.2
                    enemy.health = 140
                    enemy.max_health = 140
                
                print(f"Spawned enemy {i} at ({ex}, {ey}) with column {spawn_col}")  # Debug print
                self.enemies.append(enemy)
            else:
                print(f"Skipped enemy {i} - column {spawn_col} out of bounds")  # Debug print

        # Shockwave system
        self.shockwave_manager = ShockwaveManager()
        self.screen_shake = ScreenShake()
        
        # Shockwave cooldown to prevent spam
        self.shockwave_cooldown = 0
        self.max_shockwave_cooldown = 60  # 1 second at 60 FPS

        self.font = pygame.font.Font(None, 36)
        self.running = True
        self.paused = True  # Start paused for welcome screen
        self.show_welcome = True
        self.show_death = False
        self.pause_options = ['Resume', 'Quit', 'Enemy Speed', 'Reset']
        self.pause_selected = 0
        self.player_speed = 7
        self.enemy_speed = 3
        self.dragging_slider = None
        self.slider_x = self.window.get_width()//2 + 180  # Move slider further right
        self.slider_w = 120
        self.slider_h = 8
        self.slider_min = 1.0
        self.slider_max = 10.0
        self.slider_step = 0.5
        secwaterxpos = 518 # X position of second water death zone
        # Add flag at the end of the level (rightmost open tile)
        # Place flag at the end of the level, just above the main walkway (row 5)
        tile_cols = len(self.levels_data[0][0])
        # Position flag above the main walkway platform (row 5)
        main_walkway_y = 5 * TILE_H + level_offset_y  # Row 5 with vertical offset
        # Place flag so it sits ON TOP of the platform, extending upward
        flag_pole_height = 80
        self.flag_rect = pygame.Rect((tile_cols - 2) * TILE_W, main_walkway_y - flag_pole_height, 8, flag_pole_height)
        self.show_level_complete = False

        # Add lava hazards in the GAPS at platform level (row 5) with vertical offset
        # Position lava exactly at the same level as the main walkway platforms
        hazard_y = 5 * TILE_H + level_offset_y  # Row 5 - same level as main platforms + offset
        # Place lava in the specific gaps we created in row 5
        self.hazard_zones = [
            pygame.Rect(10*TILE_W, hazard_y, 3*TILE_W, TILE_H),  # Gap at columns 10-12
            pygame.Rect(25*TILE_W, hazard_y, 4*TILE_W, TILE_H),  # Gap at columns 25-28  
            pygame.Rect(38*TILE_W, hazard_y, 3*TILE_W, TILE_H),  # Gap at columns 38-40
        ]

        # Load paw image for menu cursor
        paw_path = os.path.join(script_dir, 'New Piskel-1.png.png')
        if os.path.exists(paw_path):
            self.paw_img = pygame.image.load(paw_path).convert_alpha()
            self.paw_img = pygame.transform.scale(self.paw_img, (32, 32))
            self.paw_img = self.paw_img
        else:
            self.paw_img = None

        # Load background image
        bg_path = os.path.join(script_dir, '..', 'Nature Landscapes Free Pixel Art', 'nature_3', 'origbig.png')
        if os.path.exists(bg_path):
            self.bg_img = pygame.image.load(bg_path).convert()
        else:
            self.bg_img = None

    def processInput(self):
        mouse_pos = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()[0]
        menu_x = self.window.get_width()//2 - 100
        menu_y = self.window.get_height()//2 - 60
        button_w, button_h = 32, 32
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                break

            # Level complete screen: any key or mouse input restarts
            if self.show_level_complete:
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    self.reset_player()
                    self.show_level_complete = False
                    self.paused = False
                continue

            # Welcome screen: any key or mouse input unpauses
            if self.show_welcome:
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    self.paused = False
                    self.show_welcome = False
                continue

            # Death screen: any key or mouse input restarts
            if self.show_death:
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    self.reset_player()
                    self.show_death = False
                    self.paused = False
                continue

            # Always allow ESC to toggle pause
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.paused = not self.paused
                break
            if self.paused:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.paused = False
                        break
                    elif event.key == pygame.K_UP:
                        self.pause_selected = (self.pause_selected - 1) % len(self.pause_options)
                    elif event.key == pygame.K_DOWN:
                        self.pause_selected = (self.pause_selected + 1) % len(self.pause_options)
                    elif event.key == pygame.K_LEFT:
                        if self.pause_options[self.pause_selected] == 'Speed':
                            self.player_speed = max(self.slider_min, self.player_speed - self.slider_step)
                        elif self.pause_options[self.pause_selected] == 'Enemy Speed':
                            self.enemy_speed = max(self.slider_min, self.enemy_speed - self.slider_step)
                    elif event.key == pygame.K_RIGHT:
                        if self.pause_options[self.pause_selected] == 'Speed':
                            self.player_speed = min(self.slider_max, self.player_speed + self.slider_step)
                        elif self.pause_options[self.pause_selected] == 'Enemy Speed':
                            self.enemy_speed = min(self.slider_max, self.enemy_speed + self.slider_step)
                    elif event.key == pygame.K_RETURN:
                        if self.pause_options[self.pause_selected] == 'Resume':
                            self.paused = False
                        elif self.pause_options[self.pause_selected] == 'Quit':
                            pygame.quit()
                            import sys
                            sys.exit()
                        elif self.pause_options[self.pause_selected] == 'Reset':
                            # Reset all enemies instead of single enemy
                            for enemy in self.enemies:
                                enemy.health = enemy.max_health
                                enemy.x_vel = 0
                                enemy.y_vel = 0
                                enemy.state = 'idle'
                                enemy.current_frame = 0
                            # Also reset player
                            self.reset_player()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = mouse_pos
                    for i, option in enumerate(self.pause_options):
                        if option == 'Speed' or option == 'Enemy Speed':
                            bx = menu_x + 220
                            by = menu_y + i*40
                            minus_rect = pygame.Rect(bx, by, button_w, button_h)
                            plus_rect = pygame.Rect(bx+button_w+10, by, button_w, button_h)
                            if minus_rect.collidepoint(mx, my):
                                if option == 'Speed':
                                    self.player_speed = max(self.slider_min, self.player_speed - self.slider_step)
                                else:
                                    self.enemy_speed = max(self.slider_min, self.enemy_speed - self.slider_step)
                            if plus_rect.collidepoint(mx, my):
                                if option == 'Speed':
                                    self.player_speed = min(self.slider_max, self.player_speed + self.slider_step)
                                else:
                                    self.enemy_speed = min(self.slider_max, self.enemy_speed + self.slider_step)
                        option_rect = pygame.Rect(menu_x, menu_y + i*40, 200, 32)
                        if option_rect.collidepoint(mx, my):
                            self.pause_selected = i
                            if option == 'Resume':
                                self.paused = False
                            elif option == 'Quit':
                                pygame.quit()
                                import sys
                                sys.exit()
                            elif option == 'Reset':
                                # Reset all enemies instead of single enemy
                                for enemy in self.enemies:
                                    enemy.health = enemy.max_health
                                    enemy.x_vel = 0
                                    enemy.y_vel = 0
                                    enemy.state = 'idle'
                                    enemy.current_frame = 0
                                # Also reset player
                                self.reset_player()
                elif event.type == pygame.MOUSEMOTION:
                    mx, my = mouse_pos
                    for i, option in enumerate(self.pause_options):
                        option_rect = pygame.Rect(menu_x, menu_y + i*40, 200, 32)
                        if option_rect.collidepoint(mx, my):
                            self.pause_selected = i
                continue
            # jump with SPACE
            if not self.paused and event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.player.jump()
            # attack with left mouse button
            if not self.paused and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # If not clicking pause button, attack
                if hasattr(self, 'pause_button_rect') and self.pause_button_rect.collidepoint(event.pos):
                    self.paused = True
                else:
                    self.player.attack()
                    
            # Shockwave attack with right mouse button
            if not self.paused and event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                if self.shockwave_cooldown <= 0:
                    # Create shockwave at player center
                    player_center_x = self.player.x + self.player.original_width // 2
                    player_center_y = self.player.y + self.player.original_height // 2
                    self.shockwave_manager.create_shockwave(player_center_x, player_center_y, 
                                                           max_radius=150, growth_rate=12, damage=75)
                    # Start screen shake
                    self.screen_shake.start_shake(duration=20, intensity=8)
                    self.shockwave_cooldown = self.max_shockwave_cooldown
        if not self.paused and not self.show_welcome and not self.show_death:
            self.player.update_velocity()

    def reset_player(self):
        # Place player at a default spawn (first open tile)
        self.player.x = 2 * self.tile_size[0]
        self.player.y = 2 * self.tile_size[1]
        self.player.is_jumping = False
        self.player.jump_velocity = 0
        self.player.health = self.player.max_health

    def update_camera(self):
            # Center camera on player, clamp to level bounds
            tile_cols = len(self.levels_data[self.current_level_idx][0])
            level_width = tile_cols * self.tile_size[0]
            screen_w = self.SCREEN_W
            # Center player
            target_x = self.player.x + self.player.hitbox.width // 2 - screen_w // 2
            # Clamp
            self.camera_x = max(0, min(target_x, level_width - screen_w))

    def update(self):
        if not self.paused and not self.show_welcome and not self.show_death:
            window_size = self.window.get_size()
            # Use platforms from current level
            platforms = self.level.platforms
            self.player.update(self.clock, window_size, platforms)
            
            # Update all enemies
            for enemy in self.enemies:
                enemy.enemy_speed = self.enemy_speed
                enemy.update(self.clock, window_size, platforms)
            
            # Update shockwave system
            self.shockwave_manager.update()
            self.screen_shake.update()
            
            # Update cooldowns
            if self.shockwave_cooldown > 0:
                self.shockwave_cooldown -= 1
                
            # Initialize player damage cooldown if not exists
            if not hasattr(self, 'player_damage_cooldown'):
                self.player_damage_cooldown = 0
            if self.player_damage_cooldown > 0:
                self.player_damage_cooldown -= 1
            
            self.update_camera()
            
            # Check shockwave collisions with all enemies
            shockwave_hits = self.shockwave_manager.check_collisions(self.enemies)
            for enemy, damage in shockwave_hits:
                enemy.take_damage(damage)
                print(f"Shockwave hit {enemy.enemy_type} for {damage} damage!")
            
            # Check if player is colliding with ANY enemy (for damage)
            player_touching_enemy = False
            player_touching_live_enemy = False
            
            # Collision detection using Rect.colliderect() for all enemies
            for enemy in self.enemies:
                collision = self.player.get_rect().colliderect(enemy.get_rect())
                
                if collision and enemy.health > 0:
                    player_touching_enemy = True
                    player_touching_live_enemy = True
                
                # Damage system: if player is attacking and colliding, deal damage
                if (collision and self.player.state == 'attack' and 
                    not getattr(self.player, 'has_dealt_damage', True) and
                    enemy.health > 0):
                    damage = getattr(self.player, 'attack_damage', 20)
                    enemy.take_damage(damage)
                    self.player.has_dealt_damage = True  # Prevent multiple hits per attack

            # Player takes damage ONCE per collision event (outside the enemy loop!)
            if (player_touching_live_enemy and self.player.state != 'attack' and 
                self.player_damage_cooldown <= 0 and self.player.health > 0):
                self.player.health = max(0, self.player.health - 10)
                print(f"Player takes damage! Health: {self.player.health}")  # Debug print
                # Play hurt animation if not dead
                if self.player.health > 0:
                    self.player.state = 'hurt'
                    self.player.current_frame = 0
                    self.player.frame_timer = 0
                self.player_damage_cooldown = 60  # Increased cooldown for better protection

            # Player death: play death animation and show death screen
            if self.player.health <= 0 and not self.show_death:
                if self.player.state != 'death':
                    self.player.state = 'death'
                    self.player.current_frame = 0
                    self.player.frame_timer = 0
                # Wait for death animation to finish, then show death screen
                if self.player.current_frame >= len(self.player.idle_frames) - 1 or self.player.state == 'death':
                    self.show_death = True
                    self.paused = True

            # Cat attacks if player is on the same platform and colliding with the cat
            player_rect = self.player.get_rect()
            for enemy in self.enemies:
                if enemy.health <= 0:
                    continue
                enemy_rect = enemy.get_rect()
                for plat in platforms:
                    if plat.y < self.SCREEN_H - self.tile_size[1] and player_rect.colliderect(plat):
                        if abs(self.player.y + self.player.original_height - plat.top) < 10:
                            if player_rect.colliderect(enemy_rect):
                                if enemy.state != 'attack':
                                    enemy.state = 'attack'
                                    enemy.current_frame = 0
                            # If already attacking, stay in attack state until animation finishes
                            elif enemy.state == 'attack':
                                if enemy.current_frame < len(enemy.attack_frames) - 1:
                                    pass  # keep attacking
                                else:
                                    enemy.state = 'walk'

            # Death zone: if player falls below the lowest platform or touches hazards, show death screen
            # Find the lowest platform y position
            lowest_platform_y = 0
            for plat in platforms:
                if plat.bottom > lowest_platform_y:
                    lowest_platform_y = plat.bottom
            # Allow a margin below the lowest platform
            death_y = lowest_platform_y + 40
            
            # Check collision with hazard zones
            player_in_hazard = False
            for hazard in self.hazard_zones:
                if player_rect.colliderect(hazard):
                    player_in_hazard = True
                    break
                    
            if player_in_hazard or self.player.y > death_y:
                self.show_death = True
                self.paused = True

            # Level complete: if player reaches flag
            if self.player.get_rect().colliderect(self.flag_rect):
                self.next_level()
    


    def render(self):
        if self.show_welcome:
            if self.bg_img:
                bg_scaled = pygame.transform.scale(self.bg_img, self.window.get_size())
                self.window.blit(bg_scaled, (0, 0))
            else:
                self.window.fill((0, 233, 88))
            font_big = pygame.font.Font(None, 72)
            font_small = pygame.font.Font(None, 36)
            lines = [
                "Welcome to Dog Game",
                "WASD/Arrow Keys - Move",
                "SPACE - Jump", 
                "Left Click - Attack",
                "Right Click - SHOCKWAVE ATTACK!",
                "ESC - Pause",
                "",
                "Press any key to start..."
            ]
            y = 120
            for i, line in enumerate(lines):
                font = font_big if i == 0 else font_small
                surf = font.render(line, True, (255,255,255))
                x = (self.window.get_width() - surf.get_width()) // 2
                self.window.blit(surf, (x, y))
                y += surf.get_height() + 10
            pygame.display.update()
            return
        if self.show_level_complete:
            if self.bg_img:
                bg_scaled = pygame.transform.scale(self.bg_img, self.window.get_size())
                self.window.blit(bg_scaled, (0, 0))
            else:
                self.window.fill((0, 233, 88))
            font_big = pygame.font.Font(None, 96)
            font_small = pygame.font.Font(None, 48)
            text1 = font_big.render("You beat Level!", True, (0,200,0))
            text2 = font_small.render("Press any key to restart", True, (255,255,255))
            x1 = (self.window.get_width() - text1.get_width()) // 2
            y1 = self.window.get_height() // 2 - 80
            x2 = (self.window.get_width() - text2.get_width()) // 2
            y2 = y1 + text1.get_height() + 40
            self.window.blit(text1, (x1, y1))
            self.window.blit(text2, (x2, y2))
            pygame.display.update()
            return
        if self.show_death:
            if self.bg_img:
                bg_scaled = pygame.transform.scale(self.bg_img, self.window.get_size())
                self.window.blit(bg_scaled, (0, 0))
            else:
                self.window.fill((0,0,0))
            font_big = pygame.font.Font(None, 96)
            font_small = pygame.font.Font(None, 48)
            text1 = font_big.render("You Died", True, (255,0,0))
            text2 = font_small.render("Press any key to restart", True, (255,255,255))
            x1 = (self.window.get_width() - text1.get_width()) // 2
            y1 = self.window.get_height() // 2 - 80
            x2 = (self.window.get_width() - text2.get_width()) // 2
            y2 = y1 + text1.get_height() + 40
            self.window.blit(text1, (x1, y1))
            self.window.blit(text2, (x2, y2))
            pygame.display.update()
            return
        if self.paused:
            pygame.mouse.set_visible(False)
            if self.bg_img:
                bg_scaled = pygame.transform.scale(self.bg_img, self.window.get_size())
                self.window.blit(bg_scaled, (0, 0))
            else:
                self.window.fill((0,0,0))
            menu_x = self.window.get_width()//2 - 100
            menu_y = self.window.get_height()//2 - 60
            button_w, button_h = 32, 32
            for i, option in enumerate(self.pause_options):
                color = (255,255,0) if i == self.pause_selected else (255,255,255)
                text = self.font.render(option, True, color)
                self.window.blit(text, (menu_x, menu_y + i*40))
                # Draw plus/minus buttons for Speed and Enemy Speed
                # if option == 'Speed':
                #     bx = menu_x + 220
                #     by = menu_y + i*40
                #     minus_rect = pygame.Rect(bx, by, button_w, button_h)
                #     plus_rect = pygame.Rect(bx+button_w+10, by, button_w, button_h)
                #     pygame.draw.rect(self.window, (80,80,80), minus_rect, border_radius=8)
                #     pygame.draw.rect(self.window, (80,80,80), plus_rect, border_radius=8)
                #     minus_text = self.font.render('-', True, (255,255,255))
                #     plus_text = self.font.render('+', True, (255,255,255))
                #     self.window.blit(minus_text, (bx+8, by+2))
                #     self.window.blit(plus_text, (bx+button_w+18, by+2))
                #     value_text = self.font.render(f"{self.player_speed:.2f}", True, (255,255,255))
                #     self.window.blit(value_text, (bx+button_w*2+28, by+2))
                if option == 'Enemy Speed':
                    bx = menu_x + 220
                    by = menu_y + i*40
                    minus_rect = pygame.Rect(bx, by, button_w, button_h)
                    plus_rect = pygame.Rect(bx+button_w+10, by, button_w, button_h)
                    pygame.draw.rect(self.window, (80,80,80), minus_rect, border_radius=8)
                    pygame.draw.rect(self.window, (80,80,80), plus_rect, border_radius=8)
                    minus_text = self.font.render('-', True, (255,255,255))
                    plus_text = self.font.render('+', True, (255,255,255))
                    self.window.blit(minus_text, (bx+8, by+2))
                    self.window.blit(plus_text, (bx+button_w+18, by+2))
                    value_text = self.font.render(f"{self.enemy_speed:.2f}", True, (255,255,255))
                    self.window.blit(value_text, (bx+button_w*2+28, by+2))
            # Draw paw cursor at mouse position
            if self.paw_img:
                mx, my = pygame.mouse.get_pos()
                self.window.blit(self.paw_img, (mx-16, my-16))
        else:
            pygame.mouse.set_visible(True)
            
            # Create buffer surface for screen shake (your method!)
            buffer = pygame.Surface((self.SCREEN_W, self.SCREEN_H))
            
            # Draw everything to the buffer instead of directly to window
            if self.bg_img:
                bg_scaled = pygame.transform.scale(self.bg_img, buffer.get_size())
                buffer.blit(bg_scaled, (0, 0))
            else:
                buffer.fill((0,233,88))

            # Draw tile-based level to buffer
            self.level.draw(buffer, camera_x=self.camera_x, show_platforms=True)

            # Draw hazard zones (lava/water) to buffer
            for hazard in self.hazard_zones:
                hazard_rect = hazard.move(-self.camera_x, 0)
                # Draw lava/water effect with animated colors
                frame_count = pygame.time.get_ticks() // 100  # Animation timer
                if frame_count % 2 == 0:
                    pygame.draw.rect(buffer, (255, 100, 0), hazard_rect)  # Orange lava
                else:
                    pygame.draw.rect(buffer, (200, 50, 0), hazard_rect)   # Dark red lava
                # Add bubbling effect
                pygame.draw.rect(buffer, (255, 200, 100), hazard_rect, 3)

            # Draw flag to buffer
            flag_rect = self.flag_rect.move(-self.camera_x, 0)
            pygame.draw.rect(buffer, (200, 200, 200), flag_rect)  # flag pole (light gray)
            # Draw the flag cloth extending from the pole
            flag_w, flag_h = 32, 20
            flag_x = flag_rect.x + flag_rect.width  # Start right at the edge of the pole
            flag_y = flag_rect.y + 12  # Position flag near top of pole
            pygame.draw.rect(buffer, (255, 0, 0), (flag_x, flag_y, flag_w, flag_h))  # red flag
            # Add flag border for better visibility
            pygame.draw.rect(buffer, (150, 0, 0), (flag_x, flag_y, flag_w, flag_h), 2)  # dark red border

            # Draw shockwaves directly to buffer with camera offset
            self.shockwave_manager.draw(buffer, camera_offset=self.camera_x)

            # Draw player and all enemies to buffer
            camera_offset = self.camera_x
            
            # Draw player with invulnerability flashing effect
            if hasattr(self, 'player_damage_cooldown') and self.player_damage_cooldown > 0:
                # Flash the player during invulnerability frames
                if (self.player_damage_cooldown // 3) % 2 == 0:  # Flash every 3 frames
                    self.player.draw(buffer, camera_x=camera_offset)
            else:
                self.player.draw(buffer, camera_x=camera_offset)
            
            for enemy in self.enemies:
                enemy.draw(buffer, camera_x=camera_offset)
                # REMOVED: duplicate enemy.draw() call that was causing double rendering
                
                # Draw enemy health bars to buffer with different colors based on enemy type
                if enemy.health > 0:
                    ebar_w = enemy.hitbox.width
                    ebar_h = 14
                    ebar_x = enemy.hitbox.x - camera_offset
                    ebar_y = enemy.hitbox.y - ebar_h - 8
                    
                    # Different colors for different enemy types
                    if enemy.max_health > 100:  # Tanky enemies
                        bar_color = (180, 100, 100)  # Dark red for tanks
                        label_text = "TANK"
                    else:  # Fast enemies
                        bar_color = (100, 180, 100)  # Green for fast enemies
                        label_text = "FAST"
                    
                    draw_health_bar(
                        buffer, ebar_x, ebar_y, ebar_w, ebar_h,
                        enemy.health, enemy.max_health,
                        label=label_text, hp_text=f"{enemy.health} HP",
                        bar_color=bar_color, border_color=(80,80,80), bg_color=(60,30,30), font=self.font
                    )

            # Draw UI elements to buffer
            bar_w, bar_h = 220, 28
            bar_x, bar_y = 30, 38
            draw_health_bar(
                buffer, bar_x, bar_y, bar_w, bar_h,
                self.player.health, self.player.max_health,
                label=None,
                hp_text=f"{self.player.health} HP",
                bar_color=(120,220,120), border_color=(60,60,60), bg_color=(60,30,30), font=self.font
            )

            # Draw pause button to buffer
            pause_button_width = 80
            pause_button_height = 30
            pause_button_x = buffer.get_width() - pause_button_width - 10
            pause_button_y = 10
            self.pause_button_rect = pygame.Rect(pause_button_x, pause_button_y, pause_button_width, pause_button_height)

            pygame.draw.rect(buffer, (100,100,100), self.pause_button_rect)
            pygame.draw.rect(buffer, (255,255,255), self.pause_button_rect, 2)
            pause_text = self.font.render("PAUSE", True, (255,255,255))
            text_rect = pause_text.get_rect()
            text_x = pause_button_x + (pause_button_width - text_rect.width) // 2
            text_y = pause_button_y + (pause_button_height - text_rect.height) // 2
            buffer.blit(pause_text, (text_x, text_y))

            # Draw shockwave cooldown indicator to buffer
            if self.shockwave_cooldown > 0:
                cooldown_text = self.font.render(f"Shockwave cooldown: {self.shockwave_cooldown//60 + 1}s", True, (255, 100, 100))
                buffer.blit(cooldown_text, (10, 100))
            else:
                ready_text = self.font.render("Right-click for SHOCKWAVE!", True, (100, 255, 100))
                buffer.blit(ready_text, (10, 100))

            # Debug: Show player damage cooldown
            if hasattr(self, 'player_damage_cooldown') and self.player_damage_cooldown > 0:
                invuln_text = self.font.render(f"Invulnerable: {self.player_damage_cooldown} frames", True, (255, 255, 100))
                buffer.blit(invuln_text, (10, 130))

            # Draw FPS to buffer
            fps = self.clock.get_fps()
            fps_text = self.font.render(f"FPS: {fps:.1f}", True, (255, 255, 255))
            buffer.blit(fps_text, (10, 10))
            
            # NOW: Get screen shake offset and blit the entire buffer with offset
            shake_x, shake_y = self.screen_shake.get_offset()
            self.window.fill((0, 0, 0))  # Clear window first
            self.window.blit(buffer, (shake_x, shake_y))
        pygame.display.update()

    def next_level(self):
        # Advance to next level or restart if last
        self.current_level_idx += 1
        if self.current_level_idx >= len(self.levels_data):
            self.current_level_idx = 0  # Loop or end game
    # Lower the level visually by adding a vertical offset
        level_offset = (0, self.SCREEN_H//2 - 3*self.tile_size[1])
        self.level = Level(self.levels_data[self.current_level_idx], self.tile_images, self.tile_size, offset=level_offset)
        self.reset_player()
        # Create new enemies for the new level
        def find_spawn_local(world_data, tile_size, col=2):
            for row in range(len(world_data)):
                if world_data[row][col] == 0 and (row == len(world_data)-1 or world_data[row+1][col] == 1):
                    x = col * tile_size[0]
                    y = row * tile_size[1] - 10
                    return x, y
            return col * tile_size[0], tile_size[1]
            
        self.enemies = []
        for i in range(4):  # More enemies in later levels
            spawn_col = 4 + i * 3
            if spawn_col < len(self.levels_data[self.current_level_idx][0]) - 2:
                ex2, ey2 = find_spawn_local(self.levels_data[self.current_level_idx], self.tile_size, col=spawn_col)
                self.enemies.append(EnemyCat(ex2, ey2))
        
        self.show_level_complete = True
        self.paused = True

    def run(self):    
        while self.running:
            self.processInput()
            self.update()
            self.render()        
            self.clock.tick(60)
            

import math
import random

# Expanding shockwave effect for attacks
class Shockwave:
    def __init__(self, x, y, max_radius=120, growth_rate=8, color=(255, 90, 25, 120), damage=50):
        self.x = x
        self.y = y
        self.radius = 10  # Start small
        self.max_radius = max_radius
        self.growth_rate = growth_rate
        self.active = True
        self.color = color  # RGBA for transparency
        self.damage = damage
        self.hit_enemies = set()  # Track which enemies we've already hit
        
    def update(self):
        if self.active:
            self.radius += self.growth_rate
            if self.radius >= self.max_radius:
                self.active = False

    def draw(self, surface, camera_offset=0):
        if self.active:
            # Calculate screen position with camera offset
            screen_x = self.x - camera_offset
            screen_y = self.y
            
            # Don't draw if completely off-screen (optimization)
            if screen_x + self.max_radius < -50 or screen_x - self.max_radius > surface.get_width() + 50:
                return
            
            # Create a surface for the shockwave with alpha transparency
            temp_surface = pygame.Surface((self.max_radius*2, self.max_radius*2), pygame.SRCALPHA)
            
            # Draw multiple rings for a more dramatic effect
            for i in range(3):
                ring_radius = max(0, int(self.radius - i*8))
                if ring_radius > 0:
                    alpha = max(20, self.color[3] - i*30)
                    ring_color = (*self.color[:3], alpha)
                    pygame.draw.circle(temp_surface, ring_color, 
                                     (self.max_radius, self.max_radius), ring_radius, 3)
            
            surface.blit(temp_surface, (screen_x - self.max_radius, screen_y - self.max_radius))

    def collides_with(self, enemy):
        """Check if shockwave collides with an enemy"""
        if enemy in self.hit_enemies:
            return False  # Already hit this enemy
            
        ex = enemy.x + enemy.original_width // 2
        ey = enemy.y + enemy.original_height // 2
        dist = math.hypot(self.x - ex, self.y - ey)
        
        if dist <= self.radius:
            self.hit_enemies.add(enemy)
            return True
        return False

class ScreenShake:
    def __init__(self):
        self.shake_duration = 0
        self.shake_intensity = 0
        self.shake_x = 0
        self.shake_y = 0
        
    def start_shake(self, duration, intensity):
        """Start a screen shake effect"""
        self.shake_duration = duration
        self.shake_intensity = intensity
        
    def update(self):
        """Update screen shake effect"""
        if self.shake_duration > 0:
            self.shake_duration -= 1
            # Random shake offset
            self.shake_x = random.randint(-self.shake_intensity, self.shake_intensity)
            self.shake_y = random.randint(-self.shake_intensity, self.shake_intensity)
            
            # Reduce intensity over time
            if self.shake_duration % 3 == 0:
                self.shake_intensity = max(0, self.shake_intensity - 1)
        else:
            self.shake_x = 0
            self.shake_y = 0
            
    def get_offset(self):
        """Get current shake offset"""
        return self.shake_x, self.shake_y

class ShockwaveManager:
    def __init__(self):
        self.shockwaves = []
        
    def create_shockwave(self, x, y, max_radius=120, growth_rate=8, damage=50):
        """Create a new shockwave"""
        shockwave = Shockwave(x, y, max_radius, growth_rate, damage=damage)
        self.shockwaves.append(shockwave)
        return shockwave
        
    def update(self):
        """Update all shockwaves and remove inactive ones"""
        self.shockwaves = [sw for sw in self.shockwaves if sw.active]
        for shockwave in self.shockwaves:
            shockwave.update()
            
    def draw(self, surface, camera_offset=0):
        """Draw all active shockwaves with camera offset"""
        for shockwave in self.shockwaves:
            shockwave.draw(surface, camera_offset)
            
    def check_collisions(self, enemies):
        """Check shockwave collisions with enemies and return hit enemies with damage"""
        hits = []
        for shockwave in self.shockwaves:
            for enemy in enemies:
                if shockwave.collides_with(enemy):
                    hits.append((enemy, shockwave.damage))
        return hits

game = Game()
game.run()