import math, random, time, numpy as np, subprocess

# --- Simulation parameters ---
FPS = 60
DURATION = 10
STEPS = int(FPS * DURATION)
G, BOUNCE = -500, 0.9
DING_COOLDOWN = 0.01
LAST_DING = 0

# --- Video parameters ---
RENDER_W, RENDER_H = 3840, 2160
CX, CY = RENDER_W//2, RENDER_H//2
CR = min(RENDER_W, RENDER_H)//2 - 50

# --- Balls setup ---
balls = [{
    "x": CX, "y": CY, "vx": 200, "vy": 0, "r": 20,
    "color": (200,50,50)
}]

# --- FFmpeg pipe ---
ffmpeg = subprocess.Popen([
    "ffmpeg","-y",
    "-f","rawvideo","-pix_fmt","rgb24",
    "-s", f"{RENDER_W}x{RENDER_H}",
    "-r", str(FPS),
    "-i","-","-c:v","libx264","-preset","fast",
    "-crf","18","output.mp4"
], stdin=subprocess.PIPE)

# --- Simple circle drawing ---
def draw_circle(frame, x, y, r, color):
    yy, xx = np.ogrid[:RENDER_H, :RENDER_W]
    mask = (xx - x)**2 + (yy - y)**2 <= r**2
    frame[mask] = color

# --- Simulation loop ---
for step in range(STEPS):
    frame = np.zeros((RENDER_H, RENDER_W, 3), dtype=np.uint8)

    new_balls = []
    now = step / FPS

    # Move + arena collisions + duplicate
    for b in balls:
        b["vy"] += G / FPS
        b["x"] += b["vx"] / FPS
        b["y"] += b["vy"] / FPS

        dx, dy = b["x"] - CX, b["y"] - CY
        dist = math.hypot(dx, dy)
        if dist + b["r"] > CR:
            nx, ny = dx/dist, dy/dist
            dot = b["vx"]*nx + b["vy"]*ny
            b["vx"] -= 2*dot*nx; b["vy"] -= 2*dot*ny
            b["vx"] *= BOUNCE; b["vy"] *= BOUNCE
            overlap = (dist + b["r"]) - CR
            b["x"] -= nx*overlap; b["y"] -= ny*overlap

            # Duplicate ball
            color = [random.randint(50,255) for _ in range(3)]
            new_balls.append({
                "x": CX, "y": CY,
                "vx": random.uniform(-300,300),
                "vy": random.uniform(100,400),
                "r": b["r"],
                "color": color
            })

        # Draw ball
        draw_circle(frame, int(b["x"]), int(b["y"]), b["r"], b["color"])

    # Ball-ball collisions
    n = len(balls)
    for i in range(n):
        bi = balls[i]
        for j in range(i+1, n):
            bj = balls[j]
            dx, dy = bj["x"]-bi["x"], bj["y"]-bi["y"]
            dist = math.hypot(dx, dy)
            min_dist = bi["r"] + bj["r"]
            if dist < min_dist and dist != 0:
                nx, ny = dx/dist, dy/dist
                dvx, dvy = bj["vx"]-bi["vx"], bj["vy"]-bi["vy"]
                dot = dvx*nx + dvy*ny
                if dot < 0:
                    bi["vx"] += dot*nx; bi["vy"] += dot*ny
                    bj["vx"] -= dot*nx; bj["vy"] -= dot*ny
                overlap = 0.5*(min_dist-dist)
                bi["x"] -= nx*overlap; bi["y"] -= ny*overlap
                bj["x"] += nx*overlap; bj["y"] += ny*overlap

    balls.extend(new_balls)

    # Draw arena
    draw_circle(frame, CX, CY, CR, [100,100,200])

    # Write frame to FFmpeg
    ffmpeg.stdin.write(frame.tobytes())

ffmpeg.stdin.close()
ffmpeg.wait()
print("Video saved as output.mp4")
