
# Tetris PvAI with Difficulty Select
import pygame, random, copy

pygame.init()

BLOCK=30
COLS,ROWS=10,20
WIDTH,HEIGHT=1000,700

BLACK=(10,12,25)
WHITE=(240,240,255)
GRAY=(70,80,120)
BG_TOP=(15,20,45)
BG_BOTTOM=(5,5,15)

screen=pygame.display.set_mode((WIDTH,HEIGHT))
pygame.display.set_caption("Tetris PvAI")
clock=pygame.time.Clock()
font=pygame.font.SysFont(None,28)
bigfont=pygame.font.SysFont(None,60)

SHAPES=[
 [[1,1,1,1]],
 [[1,1],[1,1]],
 [[0,1,0],[1,1,1]],
 [[1,0,0],[1,1,1]],
 [[0,0,1],[1,1,1]],
 [[1,1,0],[0,1,1]],
 [[0,1,1],[1,1,0]]
]

def rotate(shape):
    return [list(r) for r in zip(*shape[::-1])]

# 난이도 선택
difficulty=None
while difficulty is None:
    
    for yy in range(HEIGHT):
        c=(BG_TOP[0]+(BG_BOTTOM[0]-BG_TOP[0])*yy//HEIGHT,
           BG_TOP[1]+(BG_BOTTOM[1]-BG_TOP[1])*yy//HEIGHT,
           BG_TOP[2]+(BG_BOTTOM[2]-BG_TOP[2])*yy//HEIGHT)
        pygame.draw.line(screen,c,(0,yy),(WIDTH,yy))

    screen.blit(bigfont.render("SELECT DIFFICULTY",True,WHITE),(250,180))
    screen.blit(font.render("1 : EASY",True,WHITE),(420,300))
    screen.blit(font.render("2 : NORMAL",True,WHITE),(420,350))
    screen.blit(font.render("3 : HARD",True,WHITE),(420,400))
    pygame.display.flip()

    for e in pygame.event.get():
        if e.type==pygame.QUIT:
            pygame.quit()
            raise SystemExit
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_1:
                difficulty="easy"
            elif e.key==pygame.K_2:
                difficulty="normal"
            elif e.key==pygame.K_3:
                difficulty="hard"

AI_THINK = {"easy":3,"normal":1,"hard":0}[difficulty]
AI_ERROR = {"easy":0.30,"normal":0.10,"hard":0.0}[difficulty]
AI_HARDDROP = (difficulty == "hard")
# HARD: 강하지만 사람처럼 약간 생각 후 하드드롭
ai_drop_delay = random.randint(36,72)
ai_drop_counter = 0

class Piece:
    def __init__(self, shape=None):
        self.shape=copy.deepcopy(shape if shape else random.choice(SHAPES))
        self.x=3
        self.y=0
        self.color=(random.randint(120,255),random.randint(120,255),random.randint(120,255))

class Board:
    def __init__(self):
        self.grid=[[0]*COLS for _ in range(ROWS)]
        self.cur=Piece()
        self.next=Piece()
        self.hold=None
        self.used_hold=False
        self.score=0

    def valid(self,shape,x,y):
        for i,row in enumerate(shape):
            for j,c in enumerate(row):
                if c:
                    nx=x+j
                    ny=y+i
                    if nx<0 or nx>=COLS or ny>=ROWS:
                        return False
                    if ny>=0 and self.grid[ny][nx]:
                        return False
        return True

    def clear_lines(self):
        new=[]
        lines=0
        for r in self.grid:
            if 0 not in r:
                lines+=1
            else:
                new.append(r)
        while len(new)<ROWS:
            new.insert(0,[0]*COLS)
        self.grid=new
        self.score+=lines*100
        return lines

    def lock(self):
        p=self.cur
        for i,row in enumerate(p.shape):
            for j,c in enumerate(row):
                if c:
                    self.grid[p.y+i][p.x+j]=p.color

        lines=self.clear_lines()
        self.cur=self.next
        self.next=Piece()
        self.used_hold=False

        if not self.valid(self.cur.shape,self.cur.x,self.cur.y):
            return -1
        return lines

    def garbage(self,count):
        for _ in range(count):
            self.grid.pop(0)
            hole=random.randint(0,COLS-1)
            row=[(120,120,120)]*COLS
            row[hole]=0
            self.grid.append(row)

def evaluate(grid):
    heights=[]
    holes=0
    for c in range(COLS):
        found=False
        h=0
        for r in range(ROWS):
            if grid[r][c]:
                if not found:
                    h=ROWS-r
                    found=True
            elif found:
                holes+=1
        heights.append(h)
    bump=sum(abs(heights[i]-heights[i+1]) for i in range(COLS-1))
    return -(sum(heights)*3) - holes*80 - bump*5

def ai_move(board):
    best=[]
    rotations=[]
    s=copy.deepcopy(board.cur.shape)

    for _ in range(4):
        if s not in rotations:
            rotations.append(copy.deepcopy(s))
        s=rotate(s)

    for shape in rotations:
        width=len(shape[0])
        for x in range(COLS-width+1):
            y=0

            def valid_drop(yv):
                for i,row in enumerate(shape):
                    for j,c in enumerate(row):
                        if c:
                            nx=x+j
                            ny=yv+i
                            if nx<0 or nx>=COLS or ny>=ROWS:
                                return False
                            if ny>=0 and board.grid[ny][nx]:
                                return False
                return True

            if not valid_drop(0):
                continue

            while valid_drop(y+1):
                y+=1

            g=copy.deepcopy(board.grid)
            for i,row in enumerate(shape):
                for j,c in enumerate(row):
                    if c:
                        g[y+i][x+j]=1

            score=evaluate(g)
            best.append((score,shape,x))

    best.sort(key=lambda t:t[0],reverse=True)

    if not best:
        return

    pick=0
    if random.random()<AI_ERROR:
        pick=min(AI_THINK,len(best)-1)

    _,shape,x=best[pick]
    board.cur.shape=copy.deepcopy(shape)
    board.cur.x=x


player=Board()
ai=Board()

running=True
winner=""

fall=0

while running:

    dt=clock.tick(60)
    fall+=dt

    for e in pygame.event.get():

        if e.type==pygame.QUIT:
            running=False

        if e.type==pygame.KEYDOWN:

            p=player.cur

            if e.key==pygame.K_LEFT:
                if player.valid(p.shape,p.x-1,p.y):
                    p.x-=1

            if e.key==pygame.K_RIGHT:
                if player.valid(p.shape,p.x+1,p.y):
                    p.x+=1

            if e.key==pygame.K_DOWN:
                if player.valid(p.shape,p.x,p.y+1):
                    p.y+=1

            if e.key==pygame.K_UP:
                r=rotate(p.shape)
                if player.valid(r,p.x,p.y):
                    p.shape=r

            if e.key==pygame.K_SPACE:
                while player.valid(p.shape,p.x,p.y+1):
                    p.y+=1

            if e.key==pygame.K_c and not player.used_hold:

                if player.hold is None:
                    player.hold=player.cur
                    player.cur=player.next
                    player.next=Piece()
                else:
                    player.cur,player.hold=player.hold,player.cur

                player.cur.x=3
                player.cur.y=0
                player.used_hold=True

    if fall>500:

        fall=0

        ai_move(ai)

        if AI_HARDDROP:
            ai_drop_counter += 1
            if ai_drop_counter >= ai_drop_delay:
                p = ai.cur
                while ai.valid(p.shape, p.x, p.y+1):
                    p.y += 1

                result = ai.lock()
                if result == 2:
                    player.garbage(1)
                elif result == 3:
                    player.garbage(2)
                elif result >= 4:
                    player.garbage(4)

                ai_drop_counter = 0
                ai_drop_delay = random.randint(36,72)

        for board,enemy,name in [
            (player,ai,"AI"),
            (ai,player,"PLAYER")
        ]:

            p=board.cur

            if board.valid(p.shape,p.x,p.y+1):
                p.y+=1
            else:

                result=board.lock()

                if result==-1:
                    winner=name
                    running=False
                    break

                if result==2:
                    enemy.garbage(1)
                elif result==3:
                    enemy.garbage(2)
                elif result>=4:
                    enemy.garbage(4)

    
    for yy in range(HEIGHT):
        c=(BG_TOP[0]+(BG_BOTTOM[0]-BG_TOP[0])*yy//HEIGHT,
           BG_TOP[1]+(BG_BOTTOM[1]-BG_TOP[1])*yy//HEIGHT,
           BG_TOP[2]+(BG_BOTTOM[2]-BG_TOP[2])*yy//HEIGHT)
        pygame.draw.line(screen,c,(0,yy),(WIDTH,yy))

    def draw_board(board,ox):

        for y in range(ROWS):
            for x in range(COLS):

                rect=(ox+x*BLOCK,50+y*BLOCK,BLOCK,BLOCK)

                if board.grid[y][x]:
                    pygame.draw.rect(screen,board.grid[y][x],rect)

                pygame.draw.rect(screen,GRAY,rect,1)

        p=board.cur

        for i,row in enumerate(p.shape):
            for j,c in enumerate(row):
                if c:
                    pygame.draw.rect(
                        screen,
                        p.color,
                        (ox+(p.x+j)*BLOCK,50+(p.y+i)*BLOCK,BLOCK,BLOCK)
                    )

    def draw_small(shape,x,y,color):
        for i,row in enumerate(shape):
            for j,c in enumerate(row):
                if c:
                    pygame.draw.rect(screen,color,(x+j*18,y+i*18,18,18))

    draw_board(player,80)
    draw_board(ai,560)

    screen.blit(font.render("PLAYER",True,WHITE),(80,10))
    screen.blit(font.render("AI",True,WHITE),(560,10))

    screen.blit(font.render(f"Score {player.score}",True,WHITE),(80,660))
    screen.blit(font.render(f"Score {ai.score}",True,WHITE),(560,660))

    screen.blit(font.render("NEXT",True,WHITE),(420,80))
    draw_small(player.next.shape,420,110,(0,200,255))

    screen.blit(font.render("HOLD",True,WHITE),(420,220))
    if player.hold:
        draw_small(player.hold.shape,420,250,(255,200,0))

    pygame.display.flip()

pygame.quit()

print("Winner:", winner)
