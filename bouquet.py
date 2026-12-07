"""
bouquet.py  -  Animated 3D ASCII flower bouquet in the terminal
Based on prompt.md:
  - Orange lilies with yellow centers
  - Tulips in pink, white, yellow
  - Green stems and leaves
  - Baby's breath scattered throughout
  - Wrapping paper + letter E on the front
  - Floating hearts and sparkles
  - Spins continuously, "for you ♥" message
"""

import math, os, random, shutil, string, sys, time

# ── constants ──────────────────────────────────────────────────────────────────
FPS          = 24
SPIN_SPEED   = 0.5
CAM_DIST     = 5.0
GLITCH_STEPS = 22
MESSAGE      = "for you \u2665"
RESET        = "\033[0m"
NUM_HEARTS   = 16

# ── ANSI 256-color palettes  dark -> light ─────────────────────────────────────
C_LILY    = [130, 166, 172, 208, 214, 220]   # orange lily petals
C_YELLOW  = [100, 136, 178, 214, 220, 226]   # yellow lily center
C_RED     = [52,  88,  124, 160, 196, 203]   # red accents
C_TULIP_P = [125, 161, 168, 205, 211, 218]   # pink tulip
C_TULIP_W = [245, 250, 251, 253, 255, 255]   # white tulip
C_TULIP_Y = [100, 136, 178, 214, 220, 226]   # yellow tulip
C_GREEN   = [22,  28,  34,  35,  71,  77 ]   # leaves
C_STEM    = [22,  28,  34,  64,  70,  71 ]   # stems
C_PAPER   = [94,  101, 137, 144, 180, 187]   # wrapping paper
C_RIBBON  = [88,  125, 161, 197, 204, 211]   # ribbon
C_BABY    = [255, 255, 231, 230, 253, 255]   # baby's breath (white)
C_HEART   = [161, 197, 204, 205, 211, 218]   # floating hearts
C_MSG     = [161, 168, 205, 211, 218, 225]   # message

CHARS = string.ascii_letters + string.digits

# ── math helpers ───────────────────────────────────────────────────────────────
def norm(v):
    m = math.sqrt(v[0]**2+v[1]**2+v[2]**2) or 1.0
    return (v[0]/m, v[1]/m, v[2]/m)

def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]

def add(p, d, k):
    return (p[0]+d[0]*k, p[1]+d[1]*k, p[2]+d[2]*k)

def pt(px,py,pz,nx,ny,nz,palette,char,brightness):
    # store as tuple for faster iteration in the hot render loop
    return (px,py,pz,nx,ny,nz,palette,char,brightness)

_L = norm((-0.4, 0.7, 0.6))   # fixed light direction

# pre-build every possible ANSI color string once at startup
# ansi(palette, b) now just does a list index - zero allocation per frame
_ANSI_CACHE = [f"\033[38;5;{i}m" for i in range(256)]

# ── scene builders ─────────────────────────────────────────────────────────────

def make_lily(center, axis, radius, seed):
    """
    Lily: 6 SEPARATE narrow petals with clear gaps between them.
    Each petal is an independent elongated shape. The star-like
    silhouette with visible gaps is what makes it read as a lily.
    Petals reflex (curl back) strongly at the tip.
    Color: orange with dark spots near centre.
    """
    pts = []
    helper = (0,1,0) if abs(axis[1]) < 0.9 else (1,0,0)
    u = norm(cross(helper, axis))
    v = cross(axis, u)

    for p in range(6):
        pa    = seed + p*(math.pi/3)
        cp,sp = math.cos(pa), math.sin(pa)
        # petal direction vector in the petal plane
        pd = (cp*u[0]+sp*v[0], cp*u[1]+sp*v[1], cp*u[2]+sp*v[2])
        # side vector perpendicular to petal, in petal plane
        sd = (-sp*u[0]+cp*v[0], -sp*u[1]+cp*v[1], -sp*u[2]+cp*v[2])

        for rs in range(32):          # slightly longer petals
            t  = rs/31
            r  = t * radius
            # very narrow: max width only 14% of radius
            hw = 0.14 * radius * math.sin(math.pi * t**0.5)
            for ws in range(-3, 4):   # only 7 width samples - thin!
                w  = ws/3
                # reflex: tip curls backward (away from axis)
                reflex = 0.18 * radius * max(0, t-0.45)**2 * 6
                ax_off = axis[0]*(-reflex), axis[1]*(-reflex), axis[2]*(-reflex)
                px = center[0] + r*pd[0] + hw*w*sd[0] + ax_off[0]
                py = center[1] + r*pd[1] + hw*w*sd[1] + ax_off[1]
                pz = center[2] + r*pd[2] + hw*w*sd[2] + ax_off[2]
                # normal faces outward+upward, tilted along petal
                nx,ny,nz = norm((axis[0]*0.5+pd[0]*0.5,
                                 axis[1]*0.5+pd[1]*0.5,
                                 axis[2]*0.5+pd[2]*0.5))
                # darker near base (spots), brighter toward tip
                brite = -0.15 if t < 0.25 else 0.05
                ch = CHARS[(rs*7+ws*3+p*11)%len(CHARS)]
                pts.append(pt(px,py,pz,nx,ny,nz,C_LILY,ch,brite))

    # 6 stamens arching out - distinctive lily feature
    for i in range(6):
        sa = seed + i*(math.pi/3) + 0.28
        cs,ss = math.cos(sa), math.sin(sa)
        for rs in range(10):
            t  = rs/9
            r  = t*radius*0.5
            arch = t*t*0.07   # arch upward
            px = center[0]+r*cs*u[0]+r*ss*v[0]+axis[0]*arch
            py = center[1]+r*cs*u[1]+r*ss*v[1]+axis[1]*arch
            pz = center[2]+r*cs*u[2]+r*ss*v[2]+axis[2]*arch
            ch = '|' if rs < 8 else 'o'
            pal = C_LILY if rs < 8 else C_YELLOW
            pts.append(pt(px,py,pz,axis[0],axis[1],axis[2],pal,ch,0.2))
    return pts


def make_tulip(center, axis, petal_color, radius, seed):
    """
    Tulip: a closed egg-shaped cup - 3 outer + 3 inner petals.
    Petals curve upward and inward forming a tight oval cup.
    Completely different from the flat open lily star shape.
    """
    pts = []
    helper = (0,1,0) if abs(axis[1]) < 0.9 else (1,0,0)
    u = norm(cross(helper, axis))
    v = cross(axis, u)

    for layer in range(2):
        rot_off = seed + layer*(math.pi/3)
        r_frac  = 1.0 if layer==0 else 0.88
        for p in range(3):
            pa    = rot_off + p*(2*math.pi/3)
            cp,sp = math.cos(pa), math.sin(pa)
            pd = (cp*u[0]+sp*v[0], cp*u[1]+sp*v[1], cp*u[2]+sp*v[2])
            sd = (-sp*u[0]+cp*v[0], -sp*u[1]+cp*v[1], -sp*u[2]+cp*v[2])
            for rs in range(18):
                t  = rs/17
                # petal hugs a cylinder then curves inward at top
                r  = radius*0.50*r_frac * math.sin(math.pi*t*0.9)
                h  = radius*1.10 * (1-math.cos(math.pi*t*0.5))
                hw = radius*0.40*r_frac * math.sin(math.pi*t**0.6)
                # lean inward at tip - creates the closed cup
                lean = radius*0.40 * t*t
                for ws in range(-4, 5):
                    w  = ws/4
                    cup = 0.07*radius*w*w*t
                    px = center[0]+r*pd[0]+hw*w*sd[0]+axis[0]*(h+cup)-pd[0]*lean
                    py = center[1]+r*pd[1]+hw*w*sd[1]+axis[1]*(h+cup)-pd[1]*lean
                    pz = center[2]+r*pd[2]+hw*w*sd[2]+axis[2]*(h+cup)-pd[2]*lean
                    nx,ny,nz = norm((pd[0]*0.4+axis[0]*0.6,
                                     pd[1]*0.4+axis[1]*0.6,
                                     pd[2]*0.4+axis[2]*0.6))
                    brite = -0.12 + t*0.18 - abs(w)*0.04
                    ch = CHARS[(rs*5+ws*3+p*7+layer*11)%len(CHARS)]
                    pts.append(pt(px,py,pz,nx,ny,nz,petal_color,ch,brite))
    # dark interior at opening
    for i in range(10):
        a  = i/10*2*math.pi
        r  = radius*0.15
        h  = radius*0.95
        px = center[0]+r*math.cos(a)*u[0]+r*math.sin(a)*v[0]+axis[0]*h
        py = center[1]+r*math.cos(a)*u[1]+r*math.sin(a)*v[1]+axis[1]*h
        pz = center[2]+r*math.cos(a)*u[2]+r*math.sin(a)*v[2]+axis[2]*h
        pts.append(pt(px,py,pz,axis[0],axis[1],axis[2],C_RED,CHARS[(i*9)%len(CHARS)],-0.25))
    return pts


def make_babys_breath(positions):
    """
    Tiny single-point flowers scattered around the bouquet.
    Each is just one bright white dot with a * or . char.
    positions - list of (x,y,z)
    """
    pts = []
    for i,(x,y,z) in enumerate(positions):
        ch = '*' if i%3==0 else ('.' if i%3==1 else 'o')
        pts.append(pt(x,y,z, 0,1,0, C_BABY, ch, 0.4))
    return pts


def make_stem(base, tip):
    pts = []
    for i in range(40):
        t = i/39
        px=base[0]+(tip[0]-base[0])*t
        py=base[1]+(tip[1]-base[1])*t
        pz=base[2]+(tip[2]-base[2])*t
        pts.append(pt(px,py,pz, 0,0,1, C_STEM, CHARS[(i*7)%len(CHARS)], -0.1))
    return pts


def make_leaf(attach, direction):
    pts = []
    d    = norm(direction)
    side = norm(cross(d,(0,1,0)))
    L, W = 0.24, 0.08
    for ti in range(20):
        t = ti/19
        for wi in range(-3,4):
            hw = W*math.sin(math.pi*t)
            w  = wi/3
            px=attach[0]+d[0]*L*t+side[0]*hw*w
            py=attach[1]+d[1]*L*t+side[1]*hw*w-0.05*t*t
            pz=attach[2]+d[2]*L*t+side[2]*hw*w
            nx,ny,nz=norm(cross(side,d))
            pts.append(pt(px,py,pz,nx,ny,nz,C_GREEN,CHARS[(ti*5+wi*3)%len(CHARS)],0.0))
    return pts


def make_wrapper():
    pts = []
    y0,y1 = -0.60, 0.12
    r0,r1 = 0.07, 0.42
    rnd = random.Random(42)
    for i in range(35):
        t = i/34
        r = r0+(r1-r0)*t
        y = y0+(y1-y0)*t
        count = max(8,int(140*r))
        for j in range(count):
            ph=(j+rnd.random())/count*2*math.pi
            if t>0.88: y+=0.015*math.sin(8*ph)
            nx,ny,nz=norm((math.cos(ph),-0.3,math.sin(ph)))
            pts.append(pt(r*math.cos(ph),y,r*math.sin(ph),nx,ny,nz,
                          C_PAPER,CHARS[(i*11+j*7)%len(CHARS)],0.0))
    return pts


def make_letter_e():
    """
    Letter E built from 3D points on the front face of the wrapper.
    Placed at z=+0.22 (front face) so it faces the viewer.
    The E is made of 3 horizontal bars and 1 vertical bar.
    """
    pts = []
    by  = -0.15   # vertical centre of the E on the wrapper
    bz  =  0.22   # front face of wrapper
    pal = C_RIBBON

    # vertical bar of E (left side)
    for i in range(20):
        y = by - 0.10 + i*0.01
        pts.append(pt(-0.04, y, bz, 0,0,1, pal, 'E', 0.3))

    # top bar
    for i in range(8):
        x = -0.04 + i*0.012
        pts.append(pt(x, by+0.10, bz, 0,0,1, pal, 'E', 0.3))

    # middle bar
    for i in range(6):
        x = -0.04 + i*0.012
        pts.append(pt(x, by, bz, 0,0,1, pal, 'E', 0.3))

    # bottom bar
    for i in range(8):
        x = -0.04 + i*0.012
        pts.append(pt(x, by-0.10, bz, 0,0,1, pal, 'E', 0.3))

    return pts


def build_scene():
    rnd    = random.Random(21)
    all_pts= []
    golden = math.pi*(3-math.sqrt(5))
    neck   = (0.0,-0.10,0.0)

    # ── flower head layout: 10 total, mix of lilies and roses ─────────────────
    N = 10
    heads = []
    for i in range(N):
        el  = math.radians(88 - 64*math.sqrt(i/(N-1)))
        az  = i*golden
        d   = norm((math.cos(el)*math.cos(az), math.sin(el), math.cos(el)*math.sin(az)))
        pos = add((0,0.05,0), d, 0.95*rnd.uniform(0.93,1.06))
        heads.append((pos,d))

    # slots 0,2,5,7,9 = lilies   |   1,3,4,6,8 = tulips (pink/white/yellow)
    tulip_colors = [C_TULIP_P, C_TULIP_W, C_TULIP_Y, C_TULIP_P, C_TULIP_W]
    tulip_ci = 0
    for idx,(pos,axis) in enumerate(heads):
        if idx in (0,2,5,7,9):
            all_pts += make_lily(pos, axis, rnd.uniform(0.19,0.23), rnd.uniform(0,6.28))
        else:
            all_pts += make_tulip(pos, axis, tulip_colors[tulip_ci%len(tulip_colors)],
                                  rnd.uniform(0.16,0.20), rnd.uniform(0,6.28))
            tulip_ci += 1
        stem_base = add(pos,axis,-0.05)
        all_pts  += make_stem(stem_base, neck)
        for lh in (0.30,0.65):
            lp=(stem_base[0]+(neck[0]-stem_base[0])*lh,
                stem_base[1]+(neck[1]-stem_base[1])*lh,
                stem_base[2]+(neck[2]-stem_base[2])*lh)
            la=rnd.uniform(0,2*math.pi)
            ld=(math.cos(la)*0.7+axis[0]*0.3,-0.1,math.sin(la)*0.7+axis[2]*0.3)
            all_pts += make_leaf(lp,ld)

    # ── baby's breath: 80 tiny dots scattered in the dome ─────────────────────
    bb_pos = []
    for _ in range(80):
        a  = rnd.random()*2*math.pi
        el = rnd.uniform(0.2,1.3)
        r  = rnd.uniform(0.38,0.60)
        bb_pos.append((r*math.cos(a)*math.cos(el),
                       0.20+r*math.sin(el),
                       r*math.sin(a)*math.cos(el)))
    all_pts += make_babys_breath(bb_pos)

    all_pts += make_wrapper()
    return all_pts


# ── hearts state (animated separately, not part of scene) ─────────────────────
def init_hearts():
    hearts = []
    for _ in range(NUM_HEARTS):
        hearts.append([random.random(),           # x  0-1 fraction of cols
                       1.0+random.random(),       # y  starts below visible
                       random.uniform(0.03,0.08), # speed
                       random.uniform(0,6.28),    # phase
                       random.choice(C_HEART)])   # color
    return hearts

def update_hearts(hearts, dt):
    for h in hearts:
        h[1] -= h[2]*dt
        if h[1] < -0.1:
            h[0] = random.random()
            h[1] = 1.05
            h[4] = random.choice(C_HEART)


# ── projection & lighting ──────────────────────────────────────────────────────
def get_brightness(nx,ny,nz,base):
    b = 0.25+0.75*max(0.0,dot((nx,ny,nz),_L))+base
    return min(0.999,max(0.0,b))

def ansi(palette,b):
    return _ANSI_CACHE[palette[int(b*len(palette))]]


# ── renderer ───────────────────────────────────────────────────────────────────
# prev_grid persists between frames so we only write changed cells
_prev_grid = {}

def render(scene, angle, noise, hearts, sparkles, t, cols, rows):
    global _prev_grid

    scale = min((rows-4)/1.9, (cols-4)/4.4)
    cx    = cols/2
    cy    = rows*0.62   # shifted down so bouquet fits inside terminal

    # pre-cache trig for this angle - computed once, used for every point
    ca, sa = math.cos(angle), math.sin(angle)

    projected = []
    for (px,py,pz,nx,ny,nz,palette,char,brightness) in scene:
        # rotate around Y axis
        rx =  px*ca + pz*sa
        rz = -px*sa + pz*ca
        f  = CAM_DIST/(CAM_DIST-rz)
        col= int(cx + rx*f*scale*2.2)
        row= int(cy - py*f*scale)
        if not (0<=col<cols and 0<=row<rows-2):
            continue
        # rotate normal with same cached trig
        rnx =  nx*ca + nz*sa
        rnz = -nx*sa + nz*ca
        b   = get_brightness(rnx,ny,rnz,brightness)
        clr = ansi(palette,b)
        ch  = char if noise==0 or random.random()>noise else random.choice(CHARS)
        projected.append((rz,row,col,ch,clr))

    # Z-sort far -> near
    projected.sort(key=lambda x:x[0])

    grid_ch  = {}
    grid_col = {}
    for _,row,col,ch,clr in projected:
        grid_ch[(row,col)]  = ch
        grid_col[(row,col)] = clr

    # ── floating hearts ────────────────────────────────────────────────────────
    for h in hearts:
        col = int((h[0]+0.015*math.sin(t*1.2+h[3]))*cols) % cols
        row = int(h[1]*(rows-2))
        if 0<=row<rows-2:
            grid_ch[(row,col)]  = '\u2665'
            grid_col[(row,col)] = f"\033[38;5;{h[4]}m"

    # ── sparkles ───────────────────────────────────────────────────────────────
    for sx,sy,sz,phase,speed in sparkles:
        rx =  sx*ca + sz*sa
        rz = -sx*sa + sz*ca
        f  = CAM_DIST/(CAM_DIST-rz)
        col= int(cx + rx*f*scale*2.2)
        row= int(cy - sy*f*scale)
        if not (0<=col<cols and 0<=row<rows-2):
            continue
        tw = math.sin(t*speed+phase)
        if tw>0.85:
            grid_ch[(row,col)]='*';  grid_col[(row,col)]="\033[38;5;231m"
        elif tw>0.4:
            grid_ch[(row,col)]='+';  grid_col[(row,col)]="\033[38;5;225m"
        elif tw>0.0:
            grid_ch[(row,col)]='.';  grid_col[(row,col)]="\033[38;5;218m"

    # ── message ────────────────────────────────────────────────────────────────
    msg_row   = rows-2
    msg_start = max(0,(cols-len(MESSAGE))//2)
    shift     = int(t*5)
    for i,ch in enumerate(MESSAGE):
        c = msg_start+i
        grid_ch[(msg_row,c)]  = ch
        grid_col[(msg_row,c)] = f"\033[38;5;{C_MSG[(i+shift)%len(C_MSG)]}m"

    # ── diff render: only write cells that changed from last frame ─────────────
    # This is the key smoothness fix - avoids repainting the whole terminal.
    out = []
    for key, ch in grid_ch.items():
        clr = grid_col[key]
        prev = _prev_grid.get(key)
        if prev != (ch, clr):
            r, c = key
            # \033[row;colH moves cursor to that cell (1-indexed)
            out.append(f"\033[{r+1};{c+1}H{clr}{ch}")

    # clear cells that had content last frame but are empty this frame
    empty_code = "\033[38;5;0m"
    for key in _prev_grid:
        if key not in grid_ch:
            r, c = key
            out.append(f"\033[{r+1};{c+1}H{empty_code} ")

    # update prev_grid in-place: no new dict allocation each frame
    for key in list(_prev_grid):
        if key not in grid_ch:
            del _prev_grid[key]
    for key in grid_ch:
        _prev_grid[key] = (grid_ch[key], grid_col[key])
    return "".join(out)+RESET


# ── main ───────────────────────────────────────────────────────────────────────
def main():
    if os.name=="nt":
        os.system("")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    scene    = build_scene()
    hearts   = init_hearts()
    angle    = 0.0
    glitch   = GLITCH_STEPS
    phase    = "grow"

    # sparkles: fixed 3D positions around the bouquet
    rnd2 = random.Random(99)
    sparkles = [(rnd2.uniform(-0.9,0.9), rnd2.uniform(-0.4,1.0), rnd2.uniform(-0.9,0.9),
                 rnd2.uniform(0,6.28), rnd2.uniform(1.5,4.0)) for _ in range(28)]

    sys.stdout.write("\033[?25l\033[2J")
    last = time.perf_counter()
    start= last
    last_size = (0,0)

    try:
        while True:
            now  = time.perf_counter()
            dt   = now-last
            last = now
            t    = now-start

            size = shutil.get_terminal_size((80,30))
            cols = max(20,size.columns-1)
            rows = max(12,size.lines-1)

            # if terminal was resized, clear screen and wipe diff buffer
            if (cols,rows) != last_size:
                sys.stdout.write("\033[2J")
                _prev_grid.clear()
                last_size = (cols,rows)

            if phase=="grow":
                noise   = glitch/GLITCH_STEPS
                glitch -= 1
                if glitch<=0:
                    phase="spin"
            else:
                noise  = 0.0
                angle += SPIN_SPEED*dt

            update_hearts(hearts,dt)
            sys.stdout.write(render(scene,angle,noise,hearts,sparkles,t,cols,rows))
            sys.stdout.flush()

            wait = 1/FPS-(time.perf_counter()-now)
            if wait>0:
                time.sleep(wait)

    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET+"\033[?25h\033[2J\033[H")
        print("\033[38;5;205m\u2665\033[0m")

main()
