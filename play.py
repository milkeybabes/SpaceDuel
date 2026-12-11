"""Space Duel native arcade conversion. pip install pygame-ce."""
import argparse, math, os, time
from engine import *
from battle import Game
from station import Station
from station_battle import StationGame
from fighter_battle import FighterGame
from station_damage import shield_lines, damaged_ship_lines
from saucer_art import spark_lines
from mines import mine_lines
from comets import comet_lines
from onslaught import force_field
from hud import game_hud, screen_lines
from menu import Selector, selector_lines
from attract import Attract, cube_lines
from high_scores import ScoreBook, table_lines, game_result
from pathlib import Path
from settings import Settings, OPTIONS, settings_lines
from display_layout import layout
from artwork import EXPLOSIONS
from saucer_art import (SAUCER_SCALE, saucer_lines, SparkAnimation,
    ENEMY_SHOT_SCALE, PLAYER_SHOT_SCALE, enemy_shot_lines, player_shot_lines)

def keyboard_controls(k, pg, solo):
    """Map host keys to arcade controls; solo modes accept either keyboard side."""
    p0 = (k[pg.K_a] or (solo and k[pg.K_LEFT]),
          k[pg.K_d] or (solo and k[pg.K_RIGHT]),
          k[pg.K_w] or (solo and k[pg.K_UP]),
          k[pg.K_f] or k[pg.K_SPACE] or (solo and k[pg.K_LCTRL]),
          k[pg.K_s] or k[pg.K_LSHIFT] or (solo and (k[pg.K_RSHIFT] or k[pg.K_DOWN])))
    p1 = (k[pg.K_LEFT], k[pg.K_RIGHT], k[pg.K_UP], k[pg.K_RCTRL],
          k[pg.K_DOWN] or k[pg.K_RSHIFT])
    return p0, (False,)*5 if solo else p1

def main():
    ap=argparse.ArgumentParser(description='Space Duel native arcade conversion')
    ap.add_argument('--glow',action='store_true'); ap.add_argument('--fullscreen',action='store_true'); ap.add_argument('--gallery',action='store_true'); ap.add_argument('--frames',type=int,default=0)
    ap.add_argument('--station', choices=['solo','two'], help='linked-ship gameplay mode'); ap.add_argument('--invincible',action='store_true'); ap.add_argument('--seed',type=int); ap.add_argument('--difficulty',choices=['easy','normal','medium','hard'],default=None); ap.add_argument('--lives',type=int,choices=[3,4,5,6]); ap.add_argument('--bonus',type=int,choices=[0,8000,10000,15000])
    ap.add_argument('--fighters',choices=['solo','two']); ap.add_argument('--station-lab',action='store_true',help='retain the isolated station test laboratory')
    ap.add_argument('--debug-hud',action='store_true',help='show development statistics instead of arcade HUD')
    ap.add_argument('--direct',action='store_true',help='start gameplay immediately (development)')
    ap.add_argument('--coin-play',action='store_true',help='one credit per player; 5 inserts a coin')
    ap.add_argument('--mute',action='store_true',help='disable native sound')
    ap.add_argument('--no-attract',action='store_true',help='open selection immediately in free play')
    ap.add_argument('--test-high-score',action='store_true',help='test initials entry with temporary scores; never writes JSON')
    ap.add_argument('--no-bezel',action='store_true',help='start with the full 4:3 playfield; F10 toggles the bezel')
    args=ap.parse_args()
    settings_path=Path(__file__).resolve().with_name('settings.json')
    settings=Settings.load(settings_path)
    for name in ('difficulty','lives','bonus'):
        value=getattr(args,name)
        if value is not None:setattr(settings,name,value)
    service=None;service_row=0;service_error=False
    scorebook=ScoreBook(None if args.test_high_score else Path(__file__).resolve().with_name('high_scores.json'))
    entry=None; score_ticks=0; score_mode=0; score_highlight=[]
    mode=args.station
    two_fighters=args.fighters=='two'
    direct=bool(args.direct or args.station or args.fighters or args.station_lab or args.test_high_score)
    selector=Selector(free_play=not args.coin_play)
    menu_active=not direct; end_ticks=0
    attract=Attract(args.seed,scorebook,settings.bonus) if menu_active and not args.no_attract else None
    attract_active=attract is not None
    def new_game():
        options=dict(seed=args.seed,invincible=args.invincible,**settings.game_options())
        return StationGame(drone=mode!='two',**options) if mode and not args.station_lab else FighterGame(**options) if two_fighters and not mode else Game(**options)
    import pygame as pg
    from game_audio import Playback
    pg.mixer.pre_init(48000,-16,2,512)
    pg.init(); pg.mouse.set_visible(False)
    audio=None if args.mute else Playback(pg)
    station=Station(mode!='two') if mode and args.station_lab else None
    fullscreen=args.fullscreen; glow=args.glow; gallery=args.gallery; pause=False; ship=0; saucer_gallery=False; sparks=SparkAnimation()
    bezel_image=None; bezel_on=not args.no_bezel; bezel_cache=None; bezel_size=None
    window_size=(1280,720) if bezel_on else (1024,768)
    def open_screen(): return pg.display.set_mode((0,0) if fullscreen else window_size,pg.FULLSCREEN if fullscreen else pg.RESIZABLE)
    screen=open_screen(); pg.display.set_caption('Space Duel — native Python')
    try:bezel_image=pg.image.load(str(Path(__file__).resolve().parent/'assets'/'bezel.webp')).convert_alpha()
    except (OSError,pg.error) as exc:
        print('Optional bezel unavailable:',exc);bezel_on=False
    clock=pg.time.Clock(); font=pg.font.Font(None,22); game=new_game(); g=game.flight; station=getattr(game,"station",station); running=True; owed=0; rendered=0
    if attract_active:game=attract.game;g=game.flight;station=getattr(game,"station",None)
    if args.test_high_score:
        score_mode,_=game_result(game);entry=scorebook.qualify(score_mode,(12340,11230));game.over=True;game.sound_events[:]=['high_score'];score_highlight=entry.highlight
    while running:
        dt=min(clock.tick(120)/1000,.1)
        for e in pg.event.get():
            if e.type==pg.QUIT: running=False
            if e.type==pg.KEYDOWN:
                # Presentation controls work in every screen, including initials entry.
                if e.key==pg.K_F10 and not e.mod&pg.KMOD_CTRL:
                    if bezel_image is not None:bezel_on=not bezel_on
                    continue
                if e.key==pg.K_F11:
                    if not fullscreen:window_size=screen.get_size()
                    fullscreen=not fullscreen;screen=open_screen();continue
                if service is not None:
                    if e.key in (pg.K_ESCAPE,pg.K_F2):service=None;owed=0
                    elif e.key==pg.K_UP:service_row=(service_row-1)%len(OPTIONS)
                    elif e.key==pg.K_DOWN:service_row=(service_row+1)%len(OPTIONS)
                    elif e.key in (pg.K_LEFT,pg.K_RIGHT):service.change(service_row,-1 if e.key==pg.K_LEFT else 1);service_error=False
                    elif e.key in (pg.K_RETURN,pg.K_KP_ENTER):
                        try:service.save(settings_path)
                        except OSError:service_error=True;continue
                        settings=service;service=None;owed=0;pause=False;end_ticks=0
                        selector.open();menu_active=True;gallery=False;saucer_gallery=False
                        attract=Attract(args.seed,scorebook,settings.bonus)
                        attract_active=not args.no_attract and (selector.free_play or not selector.credits)
                        game=attract.game if attract_active else new_game();g=game.flight;station=getattr(game,'station',None);sparks=SparkAnimation()
                    continue
                if e.key==pg.K_F2 and not e.mod&pg.KMOD_CTRL and entry is None and not score_ticks:
                    service=Settings(settings.lives,settings.difficulty,settings.bonus);service_row=0;service_error=False;owed=0;continue
                if e.key==pg.K_ESCAPE: running=False
                elif e.key==pg.K_5:
                    selector.coin()
                    if menu_active and selector.credits:attract_active=False
                elif e.key==pg.K_F12:
                    os.makedirs('screenshots',exist_ok=True); pg.image.save(screen,f'screenshots/spaceduel_{time.time_ns()}.png')
                elif entry is not None or score_ticks:
                    if e.key==pg.K_g:glow=not glow
                    elif e.key==pg.K_F5:pause=not pause;owed=0
                    elif score_ticks and e.key in (pg.K_2,pg.K_TAB,pg.K_1,pg.K_RETURN):score_ticks=1
                    continue
                elif menu_active and e.key in (pg.K_2,pg.K_TAB):
                    if selector.credits:attract_active=False;selector.select()
                elif menu_active and e.key in (pg.K_1,pg.K_RETURN):
                    if attract_active and selector.credits:
                        attract_active=False;selector.select();continue
                    selected=selector.start()
                    if selected is not None:
                        mode=('two' if selected==2 else 'solo') if selected>=2 else None
                        two_fighters=selected==0
                        game=new_game();g=game.flight;station=getattr(game,'station',None)
                        menu_active=False;attract_active=False;end_ticks=0;owed=0;sparks=SparkAnimation();gallery=False;saucer_gallery=False;pause=False;ship=0
                elif menu_active and e.key==pg.K_F3:
                    selector.open();owed=0;attract=Attract(args.seed,scorebook,settings.bonus);attract_active=not args.no_attract and (selector.free_play or not selector.credits)
                    if attract_active:game=attract.game;g=game.flight;station=getattr(game,"station",None);sparks=SparkAnimation()
                elif menu_active and e.key not in (pg.K_F1,pg.K_F6,pg.K_F5,pg.K_F11,pg.K_g): continue
                elif e.key==pg.K_F1: gallery=not gallery; saucer_gallery=False
                elif e.key==pg.K_F6: saucer_gallery=not saucer_gallery; gallery=False
                elif e.key==pg.K_F3: end_ticks=0; game=new_game(); g=game.flight; owed=0; sparks=SparkAnimation(); station=getattr(game,"station",None) or (Station(mode!='two') if mode and args.station_lab else None)
                elif e.key==pg.K_F8:
                    mode=None if mode else "solo"; game=new_game();g=game.flight;station=getattr(game,"station",None) or (Station(True) if mode and args.station_lab else None);owed=0;sparks=SparkAnimation()
                elif e.key==pg.K_F9:
                    mode="solo" if mode=="two" else "two";game=new_game();g=game.flight;station=getattr(game,"station",None) or (Station(mode!="two") if args.station_lab else None);owed=0;sparks=SparkAnimation()
                elif e.key==pg.K_F2:
                    mode=None;two_fighters=not two_fighters;game=new_game();g=game.flight;station=None;owed=0;sparks=SparkAnimation()
                elif e.key==pg.K_F7:
                    if isinstance(game,StationGame):game.damage_end(1 if e.mod & pg.KMOD_SHIFT else 0,force=True)
                    elif station is not None:station.damage(1 if e.mod & pg.KMOD_SHIFT else 0,force=True)
                    elif isinstance(game,FighterGame):game.damage_end(1 if e.mod & pg.KMOD_SHIFT else 0,force=True)
                    else:game.destroy_ship()
                elif e.key==pg.K_F5: pause=not pause; owed=0
                elif e.key==pg.K_g: glow=not glow
                elif e.key==pg.K_TAB: ship=1-ship
                elif e.key==pg.K_n:
                    if game.bonus_phase:game.comets.slots=[None]*8
                    game.new_wave()
                elif e.key==pg.K_b:
                    # Debug: simulate completion of the final rock explosion.
                    if not game.bonus_phase and not game.over:
                        game.rocks=[None]*17;game.start_onslaught()
                elif e.key==pg.K_F4:
                    if e.mod & pg.KMOD_CTRL:
                        # Debug only: replace existing saucers/shot slots with a fresh pair.
                        game.saucers.ships=[None,None];game.saucers.shots=[[],[]]
                        game.saucers.enter(game,0,False,force_super=True)
                        for sau in game.saucers.ships:
                            if sau is not None:sau.fire_delay=1
                    else:
                        if game.saucers.enter(game,0,False,force_super=False):game.saucers.ships[0].fire_delay=1
                        if not game.saucers.super_active and game.saucers.ships[0] is not None and not game.saucers.ships[0].explosion:
                            game.saucers.ships[0].simple=bool(e.mod & pg.KMOD_SHIFT)
                elif e.key==pg.K_F10: game.comets.enter(game,0,bool(e.mod & pg.KMOD_SHIFT))

        k=pg.key.get_pressed()
        if audio and (service is not None or pause or menu_active or args.station_lab or gallery or saucer_gallery):audio.stop(reset=menu_active)
        audio_active=bool(audio and not (service is not None or menu_active or args.station_lab or gallery or saucer_gallery))
        def audio_frame(frame):
            if audio_active:audio.frame(game,frame)
            else:game.sound_events.clear()
        if not pause and service is None:
            owed+=dt*FPS
            while owed>=1:
                if menu_active:
                    selector.tick()
                    if attract_active and not (gallery or saucer_gallery):
                        attract.tick();game=attract.game;g=game.flight;station=getattr(game,"station",None);sparks.tick(g.frame)
                    elif gallery or saucer_gallery:g.anim.tick();sparks.tick(g.anim.frame)
                    owed-=1;continue
                if entry is not None:
                    p0,p1=keyboard_controls(k,pg,score_mode in (1,3))
                    # Preserve the existing left-Ctrl confirmation alias in every mode.
                    p0=(*p0[:3],p0[3] or k[pg.K_LCTRL],p0[4])
                    entry.tick((p0,p1));audio_frame(entry.frame);owed-=1
                    if entry.done:entry=None;score_ticks=241
                    continue
                if score_ticks:
                    score_ticks-=1;owed-=1
                    if score_ticks==0:
                        if args.test_high_score:running=False;break
                        selector.open();menu_active=True;end_ticks=0;owed=0;attract=Attract(args.seed,scorebook,settings.bonus);attract_active=not args.no_attract and (selector.free_play or not selector.credits)
                        if attract_active:game=attract.game;g=game.flight;station=getattr(game,"station",None);sparks=SparkAnimation()
                        break
                    continue
                if game.over and not args.station_lab:
                    end_ticks+=1
                    if end_ticks>=192:
                        score_mode,scores=game_result(game);entry=scorebook.qualify(score_mode,scores);score_highlight=entry.highlight
                        if entry.done:entry=None;score_ticks=255
                        else:
                            if audio:audio.stop(reset=True)
                            game.sound_events[:]=['high_score']
                        owed-=1;continue
                frame=g.frame
                if station is not None:
                    sparks.tick(station.frame)
                    p0,p1=keyboard_controls(k,pg,station.drone)
                    if isinstance(game,StationGame):game.tick_station(p0,p1);station=game.station
                    else:station.tick(p0,p1)
                    audio_frame(frame);owed-=1;continue
                sparks.tick(g.frame)
                if isinstance(game,FighterGame):
                    game.tick_fighters(*keyboard_controls(k,pg,False));audio_frame(frame);owed-=1;continue
                p0,_=keyboard_controls(k,pg,True)
                game.tick(*p0); audio_frame(frame); owed-=1
        if audio_active and not pause:audio.pump()
        artwork_rect,viewport=layout(*screen.get_size(),bezel_on and bezel_image is not None)
        vx,vy,w,h=viewport; scale=min(w/1024,h/768); ox=(w-1024*scale)/2; oy=(h-768*scale)/2
        # Render vectors into a separate clipped surface: no glow over cabinet art.
        canvas=pg.Surface((w,h)); canvas.fill((0,0,0))
        def p(x,y): return (round(ox+x*scale),round(oy+y*scale))
        def line(x,y,nx,ny,c,z):
            rgb=tuple(17*z if c&m else 0 for m in (4,2,1)); a,b=p(x,y),p(nx,ny)
            if a==b: pg.draw.circle(canvas,rgb,a,max(1,round(scale)))
            else: pg.draw.aaline(canvas,rgb,a,b)
        def art(cx,cy,lines,sz):
            for x,y,nx,ny,c,z in lines: line(cx+x*sz,cy-y*sz,cx+nx*sz,cy-ny*sz,c,z)
        def label(s,x,y):
            if args.debug_hud or gallery or saucer_gallery or args.station_lab:
                canvas.blit(font.render(s,True,(140,150,160)),p(x,y))
        def saucer_art(cx,cy,lines,sz):
            # Preserve subpixel endpoints on the tiny original-scale artwork.
            # Use a local oversampled surface; no filled dot for short rays.
            lines=list(lines)
            if not lines:return
            extent=max(1,max(abs(v) for x,y,nx,ny,c,z in lines for v in (x,y,nx,ny)))
            half=math.ceil(extent*sz*scale)+3; side=half*2+1; aa=4
            surf=pg.Surface((side*aa,side*aa)); surf.fill((0,0,0))
            center=half*aa+aa//2; k=sz*scale*aa
            for x,y,nx,ny,c,z in lines:
                if not c or not z:continue
                rgb=tuple(17*z if c&m else 0 for m in (4,2,1))
                a=(round(center+x*k),round(center-y*k)); b=(round(center+nx*k),round(center-ny*k))
                pg.draw.line(surf,rgb,a,b,aa)
            sprite=pg.transform.smoothscale(surf,(side,side))
            px,py=p(cx,cy); canvas.blit(sprite,(px-half,py-half),special_flags=pg.BLEND_ADD)
        def draw_enemies():
            for c in game.comets.slots:
                if c is None:continue
                x,y=pos(c.x,c.y)
                if c.explosion:
                    sz=2*BEAM/(2**(((c.explosion^0xf0)+0x10)>>4))
                    art(x,y,EXPLOSIONS[9+((c.explosion&14)//2)],sz)
                else:
                    saucer_art(x,y,comet_lines(c.grown,max(0,g.frame-1)),.5*BEAM)
            for m in game.mines.slots:
                if m is not None:
                    x,y=pos(m.x,m.y);saucer_art(x,y,mine_lines(m.color,g.frame),BEAM)
            for i,r in enumerate(game.rocks):
                if r is None: continue
                x,y=pos(r.x,r.y)
                if r.explosion:
                    scale_exp=2*BEAM/(2**(((r.explosion^0xf0)+0x10)>>4))
                    art(x,y,EXPLOSIONS[9+((r.explosion&14)//2)],scale_exp)
                else:
                    if attract_active and attract.special:
                        for a,b,c,d,col,z in cube_lines(i,r.size):line(x+a*BEAM,y+b*BEAM,x+c*BEAM,y+d*BEAM,col,z)
                    else:art(x,y,g.anim.lines(r.family,i&7 or 3),r.size*.5*BEAM)
            for slot,sau in enumerate(game.saucers.ships):
                if sau is None:continue
                x,y=pos(sau.x,sau.y)
                if sau.explosion:
                    sz=2*BEAM/(2**(((sau.explosion^0xf0)+0x10)>>4))
                    art(x,y,EXPLOSIONS[9+((sau.explosion&14)//2)],sz)
                else:
                    saucer_art(x,y,saucer_lines(g.anim,sau.simple,slot,sparks),SAUCER_SCALE)
            for shots in game.saucers.shots:
                for shot in shots:
                    x,y=pos(shot.x,shot.y);saucer_art(x,y,enemy_shot_lines(sparks),ENEMY_SHOT_SCALE)
        if service is not None:
            for a,b,c,d,col,z in settings_lines(service,service_row,service_error):line(a,b,c,d,col,z)
        elif entry is not None:
            for a,b,c,d,col,z in screen_lines(entry.lines()):line(a,b,c,d,col,z)
        elif score_ticks:
            for a,b,c,d,col,z in screen_lines(table_lines(scorebook,score_mode,score_highlight,255-score_ticks)):line(a,b,c,d,col,z)
        elif menu_active and not (gallery or saucer_gallery) and (not attract_active or attract.in_scores):
            for a,b,c,d,col,z in (attract.overlay(args.coin_play) if attract_active else selector_lines(selector)):line(a,b,c,d,col,z)
        elif saucer_gallery:
            label('ORIGINAL SAUCER ARTWORK CHECK  |  F6 to return',18,15)
            label('Octagon (slot 0)',170,130); label('Rotating saucer',650,130)
            saucer_art(250,285,saucer_lines(g.anim,True,0,sparks),SAUCER_SCALE*10)
            saucer_art(750,285,saucer_lines(g.anim,False,0,sparks),SAUCER_SCALE*10)
            label('10x enlargement',185,405); label('10x enlargement',685,405)
            saucer_art(250,510,saucer_lines(g.anim,True,0,sparks),SAUCER_SCALE)
            saucer_art(750,510,saucer_lines(g.anim,False,0,sparks),SAUCER_SCALE)
            label('Original gameplay scale',155,550); label('Original gameplay scale',655,550)
            art(512,510,ship_lines(0,0),.5*BEAM); label('Ship',495,550)
            saucer_art(250,620,enemy_shot_lines(sparks),ENEMY_SHOT_SCALE*8)
            saucer_art(750,620,player_shot_lines(18-(g.frame//4)%18),PLAYER_SHOT_SCALE*8)
            label('Enemy shot (8x)',185,665); label('Player shot (8x)',685,665)
            label('G glow   F5 pause   F12 screenshot',18,705)
        elif gallery:
            for i,name in enumerate(FAMILIES):
                cx=170+342*(i%3); cy=120+220*(i//3)
                art(cx,cy,g.anim.lines(i),2*BEAM if i!=8 else 3*BEAM); label(name,cx-75,cy+83)
            art(410,715,ship_lines(g.frame*2,0,True),.9); art(610,715,ship_lines(g.frame*2,1,True),.9)
        elif station is not None:
            if isinstance(game,StationGame):draw_enemies()
            rod=station.rod()
            if rod:
                end,(dx,dy)=rod
                for wx in (-W,0,W):
                    for wy in (-H,0,H):
                        x,y=pos(end.x+wx,end.y+wy)
                        nx,ny=x+dx*.5*BEAM,y-dy*.5*BEAM
                        line(x,y,nx,ny,6,10)
                        if 0<station.fuse<0x80:
                            art(nx,ny,spark_lines(sparks.angles,sparks.frame,7,15),BEAM)
            for i,s in enumerate(station.ships):
                x,y=pos(s.x,s.y)
                if not s.absent:
                    if s.explosion is None or (s.damaged and not s.delay and station.frame&4):
                        art(x,y,damaged_ship_lines(s.angle,i,s.thrust and not attract_active and bool(station.frame&4) and not (station.drone and i==1) and s.explosion is None,s.damaged,s.entry,station.frame),.5*BEAM)
                    if s.explosion is not None:
                        art(x,y,s.explosion.lines(i),BEAM)
                    if s.shield and s.explosion is None:art(x,y,shield_lines(s.shield_energy),BEAM)
                for shot in s.shots:
                    x,y=pos(shot.x,shot.y);saucer_art(x,y,player_shot_lines(shot.life,i),PLAYER_SHOT_SCALE)
            if isinstance(game,StationGame):
                label(f'SCORE {game.score:06d}  STATIONS {game.lives}  WAVE {game.wave:02d}  SHIELD {station.ships[0].shield_energy>>8:03d} / {station.ships[1].shield_energy>>8:03d}',18,15)
                if game.over:label('GAME OVER   |   1 to restart',410,384)
                elif game.delay and g.frame&4:label(f'BONUS LEVEL {game.level}0',420,384)
                if args.invincible:label('INVINCIBLE',870,15)
            else:
                label(('SINGLE PLAYER' if station.drone else 'TWO PLAYER')+' SPACE STATION  |  DAMAGE LAB',18,15)
                label(f'BAR {station.bar>>8:03d}  ANGULAR {station.angular}  VX {station.vx}  VY {station.vy}',18,42)
                label('F7 damage red / Shift+F7 green   |   S / Left Shift or Down / Right Shift shields   |   F3 reset',18,70)
                if not station.fuse:label('STATION LOST — F3 to reset laboratory',300,100)
        elif isinstance(game,FighterGame):
            draw_enemies()
            for i,s in enumerate(game.fighters):
                x,y=pos(s.x,s.y)
                if game.active(i) or (s.explosion and s.opponent_hit and g.frame&4):
                    art(x,y,damaged_ship_lines(s.angle,i,s.thrust and not attract_active and bool(g.frame&4),s.damaged,s.entry,g.frame),.5*BEAM)
                elif s.explosion and not s.opponent_hit:art(x,y,s.explosion.lines(i),BEAM)
                if game.active(i) and s.shield:art(x,y,shield_lines(s.shield_energy),BEAM)
                for shot in s.shots:
                    x,y=pos(shot.x,shot.y);saucer_art(x,y,player_shot_lines(shot.life,i),PLAYER_SHOT_SCALE)
                label(f'P{i+1} SCORE {s.points:06d}  SHIPS {s.reserve+int(game.active(i) and not s.damaged)}  SHIELD {s.shield_energy>>8:03d}',18+i*510,15)
            label(f'WAVE {game.wave:02d}  COMPETITIVE FIGHTERS',350,42)
            if game.over:label('GAME OVER   |   1 to restart',410,384)
            elif game.delay and g.frame&4:label(f'BONUS LEVEL {game.level}0',420,384)
        else:
            draw_enemies()
            cx,cy=pos(g.x,g.y)
            if not game.respawn and not game.over:
                art(cx,cy,damaged_ship_lines(g.angle,ship,g.thrust and bool(g.frame&4),False,game.entering,g.frame),.5*BEAM)
            elif game.ship_explosion is not None:
                if game.ship_explosion.started:
                    art(cx,cy,game.ship_explosion.lines(ship),BEAM)
                else:
                    # Original collision follows MOTION/drawing; the first
                    # fragment list is produced on the next game update.
                    art(cx,cy,ship_lines(g.angle,ship),.5*BEAM)
            if g.shield and not game.respawn and not game.over:
                art(cx,cy,shield_lines(g.shield_energy),BEAM)
            for shot in g.shots:
                x,y=pos(shot.x,shot.y); saucer_art(x,y,player_shot_lines(shot.life,ship),PLAYER_SHOT_SCALE)
            label(f'SCORE {game.score:06d}    SHIPS {game.lives}    WAVE {game.wave:02d}    SHIELD {g.shield_energy>>8:03d}    BONUS +{(game.level-1)*10}',18,15)
            if game.over: label('GAME OVER   |   1 to restart',410,384)
            elif game.delay and g.frame&4: label(f'BONUS LEVEL {game.level}0',420,384)
            if args.invincible: label('INVINCIBLE',870,15)
        if service is None and menu_active and attract_active and not attract.in_scores and not (gallery or saucer_gallery):
            for a,b,c,d,col,z in attract.overlay(args.coin_play):line(a,b,c,d,col,z)
        if service is None and entry is None and not score_ticks and not menu_active and game.comtimer and not gallery and not saucer_gallery and not args.station_lab:
            for x,y,nx,ny,c,z in force_field(max(0,g.frame-1)):
                if c:line(x*BEAM,y*BEAM,nx*BEAM,ny*BEAM,c,z)
        if service is None and entry is None and not score_ticks and not (menu_active or gallery or saucer_gallery or args.station_lab or args.debug_hud):
            for a,b,c,d,col,z in game_hud(game):line(a,b,c,d,col,z)
        if service is None:label('Ctrl+F2 fighter modes   F8 station / fighter   F9 linked controls   F4 saucer   F7 ship death   N next wave',18,744)
        if glow:
            small=pg.transform.smoothscale(canvas,(max(1,w//8),max(1,h//8))); halo=pg.transform.smoothscale(small,(w,h)); canvas.blit(halo,(0,0),special_flags=pg.BLEND_ADD)
        screen.fill((0,0,0));screen.blit(canvas,(vx,vy))
        if artwork_rect is not None:
            ax,ay,aw,ah=artwork_rect
            if bezel_size!=(aw,ah):
                bezel_cache=pg.transform.smoothscale(bezel_image,(aw,ah));bezel_size=(aw,ah)
            screen.blit(bezel_cache,(ax,ay))
        pg.display.flip(); rendered+=1
        if args.frames and rendered>=args.frames: running=False
    pg.quit()
if __name__=='__main__': main()
