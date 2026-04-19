import pygame
from collections import deque
import math
import random
import gamspy as gp

# --- 1. AYARLAR VE LABİRENT ---
maze = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0.8,0,1,0,0,0,0.5,0,0,0,1],
    [1,0,1,1,1,0,1,0,1,1,1,1,1,0,1],
    [1,0.8,1,0,0,0.5,0,0,0,0,0,0.8,1,0,1],
    [1,0,1,0,1,1,1,1,1,1,1,0,1,0,1],
    [1,0.5,0,0,1,0.8,0.5,0,0,0.5,1,0,0.5,0,1],
    [1,1,1,0,1,0.5,1,1,1,0,1,1,1,0,1],
    [1,0,0,0.8,0,0.5,1,0,1,0.8,0,0,1,0,1],
    [1,0,1,1,1,1,1,0,1,1,1,0.1,1,0,1],
    [1,0,0.5,0,0,0,0.8,0,0,0.5,1,0,0.5,0,1],
    [1,1,1,1,1,0.5,1,1,1,0,1,1,1,1,1],
    [1,0,0.8,0,1,0,1,0.5,0,0,1,0,0.8,0,1],
    [1,0,1,0,0.5,0,1,0,1,0,0,0,1,0,1],
    [1,0,0.8,0,0.5,0,0.8,0,1,0.5,0,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
]

class Optimizer:
    def __init__(self, maze):
        self.maze = maze
        self.cached_path = []

    def get_bfs_path(self, start, end):
        queue = deque([(start, [])])
        visited = {tuple(start)}
        while queue:
            (x, y), path = queue.popleft()
            if [x, y] == end: return path
            for dx, dy in [(1,0), (-1,0), (0,1), (0,-1)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < 15 and 0 <= ny < 15 and self.maze[ny][nx] != 1 and (nx, ny) not in visited:
                    visited.add((nx, ny))
                    queue.append(((nx, ny), path + [[nx, ny]]))
        return []

    def solve_with_gamspy(self, start, end):
        try:
            m = gp.Container()
            nodes = [(r, c) for r in range(15) for c in range(15) if self.maze[r][c] != 1]
            i = m.addSet("i", records=[f"n{r}_{c}" for r, c in nodes])
            j = m.addAlias("j", i)
            d = m.addParameter("d", [i, j])
            edges = []
            for r, c in nodes:
                for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                    nr, nc = r + dr, c + dc
                    if (nr, nc) in nodes:
                        cost = 1 + (self.maze[nr][nc] * 20)
                        edges.append((f"n{r}_{c}", f"n{nr}_{nc}", cost))
            d.setRecords(edges)
            x = m.addVariable("x", "binary", [i, j])
            source, sink = f"n{start[1]}_{start[0]}", f"n{end[1]}_{end[0]}"
            balance = m.addEquation("balance", [i])
            balance[i] = gp.Sum(j.where[d[i, j]], x[i, j]) - gp.Sum(j.where[d[j, i]], x[j, i]) == \
                         (1 if i == source else (-1 if i == sink else 0))
            model = m.addModel("path", "MIP", [balance], minimize=gp.Sum([i, j].where[d[i, j]], x[i, j] * d[i, j]))
            model.solve()
            self.cached_path = self.get_bfs_path(start, end)
        except:
            self.cached_path = self.get_bfs_path(start, end)

# --- PYGAME KURULUM ---
pygame.init()
cell_size = 40
screen = pygame.display.set_mode((15 * cell_size + 200, 15 * cell_size))
pygame.display.set_caption("AGU Hackathon - Toxic Optimizer")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 16, bold=True)
big_font = pygame.font.SysFont("Arial", 26, bold=True)

# Değişkenler
player = [1, 1]
monster = [13, 13]
ammo_stations = [[1, 13], [13, 1], [7, 7]]
exit_gate = [13, 13]
monster_alive = True
is_poisoned = False  # ZEHİR KONTROLÜ
player_health = 100.0
score = 0
game_state = "PLAYING"
password_input = ""
correct_password = str(random.randint(100, 999))
countdown = 15.0

opt = Optimizer(maze)
current_target = ammo_stations[0] if ammo_stations else exit_gate
opt.solve_with_gamspy(player, current_target)

# --- ANA DÖNGÜ ---
running = True
while running:
    dt = clock.tick(15) / 1000.0
    screen.fill((0, 0, 0))

    # 1. Çizimler
    for y, row in enumerate(maze):
        for x, cell in enumerate(row):
            color = (30, 30, 30) if cell == 1 else (170, 170, 170)
            if cell == 0.5: color = (130, 130, 80)
            elif cell == 0.8: color = (80, 80, 40)
            pygame.draw.rect(screen, color, (x*cell_size, y*cell_size, cell_size, cell_size))

    # ZEHİR EFEKTİ (Yeşil Filtre)
    if is_poisoned:
        poison_surface = pygame.Surface((15*cell_size, 15*cell_size), pygame.SRCALPHA)
        poison_surface.fill((0, 255, 0, 40)) # Hafif şeffaf yeşil
        screen.blit(poison_surface, (0,0))

    # Yan Panel
    pygame.draw.rect(screen, (20, 20, 20), (15*cell_size, 0, 200, 15*cell_size))
    screen.blit(big_font.render("CONDITION", True, (0, 255, 255)), (15*cell_size+50, 20))
    screen.blit(font.render(f"SCORE: {int(score)}", True, (255, 255, 255)), (15*cell_size+20, 70))
    
    # Sağlık Barı Görselleştirme
    hp_label = "LIVE" if not is_poisoned else "POISONED!"
    hp_color = (0, 255, 0) if not is_poisoned else (255, 50, 50)
    screen.blit(font.render(hp_label, True, hp_color), (15*cell_size+20, 100))
    pygame.draw.rect(screen, (100, 0, 0), (15*cell_size+20, 125, 160, 20))
    pygame.draw.rect(screen, hp_color, (15*cell_size+20, 125, player_health * 1.6, 20))

    # Objeler
    if not monster_alive:
        pygame.draw.rect(screen, (0, 255, 255), (exit_gate[0]*cell_size, exit_gate[1]*cell_size, cell_size, cell_size))
        screen.blit(font.render("GATE", True, (0,0,0)), (exit_gate[0]*cell_size+5, exit_gate[1]*cell_size+10))

    for ammo in ammo_stations:
        pygame.draw.circle(screen, (255, 255, 0), (ammo[0]*cell_size+20, ammo[1]*cell_size+20), 10)

    # Karakterler
    pygame.draw.rect(screen, (0, 255, 0), (player[0]*cell_size+5, player[1]*cell_size+5, cell_size-10, cell_size-10))
    if monster_alive:
        pygame.draw.rect(screen, (255, 0, 0), (monster[0]*cell_size+5, monster[1]*cell_size+5, cell_size-10, cell_size-10))

    # 2. Olaylar
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
        
        if game_state == "PLAYING" and event.type == pygame.KEYDOWN:
            # Yokuş Etkisi
            move_chance = 1.0 - maze[player[1]][player[0]]
            if random.random() < max(0.4, move_chance):
                new_p = player.copy()
                if event.key == pygame.K_w: new_p[1] -= 1
                elif event.key == pygame.K_s: new_p[1] += 1
                elif event.key == pygame.K_a: new_p[0] -= 1
                elif event.key == pygame.K_d: new_p[0] += 1
                
                if 0 <= new_p[0] < 15 and 0 <= new_p[1] < 15 and maze[new_p[1]][new_p[0]] != 1:
                    if opt.cached_path and new_p == opt.cached_path[0]:
                        score += 50
                        opt.cached_path.pop(0)
                    else: score -= 10
                    player = new_p

        elif game_state == "PASSWORD" and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                if password_input == correct_password: game_state = "WIN"
                else: password_input = ""
            elif event.key == pygame.K_BACKSPACE: password_input = password_input[:-1]
            elif event.unicode.isdigit(): password_input += event.unicode

    # 3. Mantık
    if game_state == "PLAYING":
        # ZEHİR HASARI SİSTEMİ
        if is_poisoned:
            player_health -= 6.0 * dt # Saniyede 6 can eksilir (Yaklaşık 16 saniye ömür)
            if player_health <= 0:
                game_state = "LOSE"

        if monster_alive:
            # Dengeli Canavar Hızı
            m_path = opt.get_bfs_path(monster, player)
            if m_path and random.random() < 0.18: 
                monster = m_path[0]
            
            if player == monster:
                if not ammo_stations: # Canavar Öldürme
                    monster_alive = False
                    is_poisoned = True # ZEHİR BAŞLAR!
                    score += 1500
                    opt.solve_with_gamspy(player, exit_gate)
                else: 
                    game_state = "LOSE"

        if player in ammo_stations:
            ammo_stations.remove(player)
            score += 300
            target = ammo_stations[0] if ammo_stations else exit_gate
            opt.solve_with_gamspy(player, target)

        # Kapıya ulaşma kontrolü (Zehirliyken çıkış)
        if not monster_alive and player == exit_gate:
            game_state = "PASSWORD"

    # 4. Ekranlar
    if game_state == "PASSWORD":
        # Şifre ekranındayken de zehir can götürmeye devam eder!
        if is_poisoned: player_health -= 4.0 * dt
        if player_health <= 0 or countdown <= 0: game_state = "LOSE"
        
        countdown -= dt
        s = pygame.Surface((15*cell_size+200, 15*cell_size), pygame.SRCALPHA)
        s.fill((0,0,0,220)); screen.blit(s, (0,0))
        txt = big_font.render(f"SECURITY PASSWORD: {correct_password}", True, (0,255,255))
        inp = big_font.render(f"> {password_input}", True, (255,255,255))
        tmr = font.render(f"GATE İS LOCKED: {countdown:.1f}s", True, (255,0,0))
        screen.blit(txt, (140, 200)); screen.blit(inp, (220, 260)); screen.blit(tmr, (180, 320))

    elif game_state == "WIN":
        screen.fill((0, 80, 0))
        lbl = big_font.render(f"SUCCESSFULLY ESCAPED! SCORE: {int(score)}", True, (255,255,255))
        screen.blit(lbl, (80, 280))
    elif game_state == "LOSE":
        screen.fill((80, 0, 0))
        reason = "POISONED!" if player_health <= 0 else "MONSTER CAUGHT!"
        lbl = big_font.render(f"LOSE: {reason}", True, (255,255,255))
        screen.blit(lbl, (120, 280))

    pygame.display.flip()

pygame.quit()