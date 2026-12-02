from __future__ import annotations
import json, queue, random, time
from pathlib import Path
import pygame
from byb_stream import SignalReceiver, SlidingFeatureExtractor, GripDetector

WIDTH,HEIGHT=1000,520; GROUND=420; CONFIG=Path('calibration/calibration.json')
class Player:
    def __init__(self): self.x=120; self.y=GROUND-58; self.vy=0; self.w=42; self.h=58
    def jump(self):
        if self.y >= GROUND-self.h-1: self.vy=-760
    def update(self,dt): self.vy+=1900*dt; self.y+=self.vy*dt; self.y=min(self.y,GROUND-self.h); self.vy=0 if self.y>=GROUND-self.h else self.vy
    @property
    def rect(self): return pygame.Rect(self.x,int(self.y),self.w,self.h)

def main():
    cfg=json.loads(CONFIG.read_text(encoding='utf-8'))
    receiver=SignalReceiver(); receiver.start(); extractor=None
    detector=GripDetector(cfg['threshold_on'],cfg['threshold_off'],2,2,8); latest_rms=0; active=False
    pygame.init(); screen=pygame.display.set_mode((WIDTH,HEIGHT)); pygame.display.set_caption('EMG Runner'); font=pygame.font.SysFont(None,30); clock=pygame.time.Clock()
    player=Player(); obstacles=[]; spawn=1.2; speed=360; score=0; game_over=False; running=True
    try:
        while running:
            dt=min(clock.tick(60)/1000,0.05)
            for event in pygame.event.get():
                if event.type==pygame.QUIT: running=False
                if event.type==pygame.KEYDOWN and event.key==pygame.K_SPACE:
                    if game_over: player=Player(); obstacles=[]; score=0; game_over=False
                    else: player.jump()
            for p in receiver.drain():
                if extractor is None or extractor.sample_rate!=p.sample_rate or extractor.channel_count!=p.channel_count:
                    extractor=SlidingFeatureExtractor(p.sample_rate,p.channel_count)
                for f in extractor.add(p.samples,p.first_sample_index):
                    latest_rms=float(f.rms[cfg['channel']]); active,rising=detector.update(latest_rms)
                    if rising and not game_over: player.jump()
            if not game_over:
                player.update(dt); spawn-=dt
                if spawn<=0: obstacles.append(pygame.Rect(WIDTH,GROUND-50,32,50)); spawn=random.uniform(1.0,1.8)
                for o in obstacles: o.x-=int(speed*dt)
                obstacles=[o for o in obstacles if o.right>0]
                if any(player.rect.colliderect(o) for o in obstacles): game_over=True
                score+=dt
            screen.fill((20,25,35)); pygame.draw.line(screen,(180,180,190),(0,GROUND),(WIDTH,GROUND),3)
            pygame.draw.rect(screen,(80,200,240),player.rect)
            for o in obstacles: pygame.draw.rect(screen,(240,120,80),o)
            status='GRIP' if active else 'REST'; color=(255,170,50) if active else (100,220,140)
            screen.blit(font.render(f'RMS {latest_rms:.1f}  threshold {cfg["threshold_on"]:.1f}  {status}',True,color),(25,20))
            screen.blit(font.render(f'Score {score:.1f}',True,(230,230,235)),(25,55))
            if game_over:
                t=font.render('Game over - press SPACE to restart',True,(255,230,100)); screen.blit(t,t.get_rect(center=(WIDTH//2,HEIGHT//2)))
            pygame.display.flip()
    finally: receiver.stop(); pygame.quit()
if __name__=='__main__': main()
