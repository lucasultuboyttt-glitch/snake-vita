#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <psp2/ctrl.h>
#include <psp2/kernel/processmgr.h>
#include <psp2/kernel/threadmgr.h>
#include <vita2d.h>

#define SW 960
#define SH 544
#define CELL 20
#define COLS 44
#define ROWS 22
#define MAX_SNAKE 220
#define MAX_BLOCKS 80

typedef struct { int x,y; } Point;
typedef enum { MENU, PLAYING, PAUSED, GAMEOVER, WIN } State;

static Point snake[MAX_SNAKE], food, blocks[MAX_BLOCKS];
static int snake_len, block_count, dx, dy, ndx, ndy, score, best_score;
static int boss_mode, boss_hp, boss_x, boss_y, tick_count, speed_ms;
static State state = MENU;
static unsigned int old_buttons;
static vita2d_pgf *g_font;
static unsigned long long last_step;

static unsigned long long now_ms(void) { return (unsigned long long)(sceKernelGetProcessTimeWide()/1000ULL); }
static int on_snake(int x,int y) { int i; for(i=0;i<snake_len;i++) if(snake[i].x==x&&snake[i].y==y) return 1; return 0; }
static int on_block(int x,int y) { int i; for(i=0;i<block_count;i++) if(blocks[i].x==x&&blocks[i].y==y) return 1; return 0; }
static void spawn_food(void) { int tries=0; do { food.x=rand()%COLS; food.y=rand()%ROWS; tries++; } while((on_snake(food.x,food.y)||on_block(food.x,food.y))&&tries<2000); }
static void start_game(int boss) {
    int i; boss_mode=boss; score=0; snake_len=5; dx=1;dy=0;ndx=1;ndy=0; speed_ms=135;block_count=0;tick_count=0;
    for(i=0;i<snake_len;i++){snake[i].x=12-i;snake[i].y=11;}
    if(boss_mode){ for(i=0;i<18;i++){blocks[block_count].x=23+(i%6);blocks[block_count].y=4+(i/6)*5;block_count++;} boss_hp=100;boss_x=38;boss_y=11; }
    spawn_food();state=PLAYING;last_step=now_ms();
}
static void draw_text(float x,float y,const char *s,unsigned int c,float scale){vita2d_pgf_draw_text(g_font,x,y,c,scale,s);}
static void rect(int x,int y,int w,int h,unsigned int c){vita2d_draw_rectangle(x,y,w,h,c);}
static void draw_center(const char *s,int y,unsigned int c,float scale){float w=vita2d_pgf_text_width(g_font,scale,s);draw_text((SW-w)/2,y,s,c,scale);}
static void draw_game(void){
    int x,y,i; char buf[80];
    vita2d_start_drawing();vita2d_clear_screen();
    draw_text(28,38,"SNAKE REMASTERED",RGBA8(115,240,162,255),1.0f);
    sprintf(buf,"PUNTI %d",score);draw_text(760,38,buf,RGBA8(235,243,255,255),0.8f);
    if(boss_mode){sprintf(buf,"BOSS HP %d",boss_hp);draw_text(760,64,buf,RGBA8(199,139,255,255),0.7f);rect(760,72,160,7,RGBA8(50,60,80,255));rect(760,72,(160*boss_hp)/100,7,RGBA8(185,110,255,255));}
    rect(28,58,COLS*CELL+4,ROWS*CELL+4,RGBA8(35,55,78,255));rect(30,60,COLS*CELL,ROWS*CELL,RGBA8(5,10,18,255));
    for(x=0;x<COLS;x++)for(y=0;y<ROWS;y++)if((x+y)%2==0)rect(30+x*CELL,60+y*CELL,CELL,CELL,RGBA8(8,15,25,255));
    for(i=0;i<block_count;i++)rect(31+blocks[i].x*CELL,61+blocks[i].y*CELL,18,18,RGBA8(94,112,135,255));
    rect(31+food.x*CELL,61+food.y*CELL,18,18,RGBA8(255,104,126,255));
    for(i=snake_len-1;i>=0;i--)rect(31+snake[i].x*CELL,61+snake[i].y*CELL,18,18,i==0?RGBA8(148,255,185,255):RGBA8(54,187,117,255));
    if(boss_mode){rect(31+boss_x*CELL,61+boss_y*CELL,18,18,RGBA8(186,117,255,255));}
    if(state==MENU){rect(210,160,540,230,RGBA8(16,28,45,245));draw_center("SNAKE REMASTERED",218,RGBA8(115,240,162,255),1.35f);draw_center("VITA EDITION",250,RGBA8(190,210,232,255),0.85f);draw_center("X  CLASSIC",302,RGBA8(255,255,255,255),0.9f);draw_center("O  BOSS FIGHT",332,RGBA8(199,139,255,255),0.9f);draw_center("D-PAD o STICK per muoverti",366,RGBA8(155,177,204,255),0.7f);}
    else if(state==PAUSED){rect(300,215,360,110,RGBA8(16,28,45,245));draw_center("PAUSA",260,RGBA8(255,255,255,255),1.2f);draw_center("X PER RIPRENDERE",300,RGBA8(115,240,162,255),0.8f);}
    else if(state==GAMEOVER||state==WIN){rect(270,205,420,135,RGBA8(16,28,45,245));draw_center(state==WIN?"HAI VINTO!":"PARTITA FINITA",252,state==WIN?RGBA8(115,240,162,255):RGBA8(255,120,135,255),1.1f);draw_center("X PER RIGIOCARE   O PER MENU",300,RGBA8(235,243,255,255),0.72f);}
    draw_text(30,535,"START: pausa  |  X: conferma  |  O: indietro",RGBA8(130,150,178,255),0.62f);
    vita2d_end_drawing();vita2d_swap_buffers();
}
static void step_game(void){
    Point head;int i;
    dx=ndx;dy=ndy;head.x=snake[0].x+dx;head.y=snake[0].y+dy;
    if(head.x<0||head.x>=COLS||head.y<0||head.y>=ROWS||on_block(head.x,head.y)){state=GAMEOVER;return;}
    for(i=0;i<snake_len-1;i++)if(snake[i].x==head.x&&snake[i].y==head.y){state=GAMEOVER;return;}
    for(i=snake_len;i>0;i--) { snake[i]=snake[i-1]; }
    snake[0]=head;
    if(head.x==food.x&&head.y==food.y){if(snake_len<MAX_SNAKE-1)snake_len++;score+=10;if(score>best_score)best_score=score;spawn_food();if(speed_ms>65)speed_ms-=2;}
    if(boss_mode){tick_count++;if(tick_count%10==0){boss_x--;if(boss_x<30)boss_x=38;if((rand()%3)==0)boss_y+=(rand()%3)-1;if(boss_y<1)boss_y=1;if(boss_y>=ROWS-1)boss_y=ROWS-2;}
        if(head.x==boss_x-1&&head.y==boss_y){boss_hp-=20;score+=5;if(boss_hp<=0){state=WIN;if(score>best_score)best_score=score;}}
    }
}
int main(void){
    SceCtrlData pad;unsigned int b,pressed;int running=1;
    srand((unsigned int)time(NULL));sceCtrlSetSamplingMode(SCE_CTRL_MODE_ANALOG);
    vita2d_init();vita2d_set_clear_color(RGBA8(7,13,24,255));g_font=vita2d_load_default_pgf();
    while(running){sceCtrlPeekBufferPositive(0,&pad,1);b=pad.buttons;pressed=b&~old_buttons;old_buttons=b;
        if(state==MENU){if(pressed&SCE_CTRL_CROSS)start_game(0);else if(pressed&SCE_CTRL_CIRCLE)start_game(1);else if(pressed&SCE_CTRL_START)running=0;}
        else if(state==PLAYING){if(pressed&SCE_CTRL_START)state=PAUSED;
            {int sx=(int)pad.lx-128,sy=(int)pad.ly-128;unsigned int dir=pressed;
             if(abs(sx)>=abs(sy)){if(sx>50)dir|=SCE_CTRL_RIGHT;else if(sx<-50)dir|=SCE_CTRL_LEFT;}else{if(sy>50)dir|=SCE_CTRL_DOWN;else if(sy<-50)dir|=SCE_CTRL_UP;}
             if((dir&SCE_CTRL_UP)&&dy!=1){ndx=0;ndy=-1;}else if((dir&SCE_CTRL_DOWN)&&dy!=-1){ndx=0;ndy=1;}else if((dir&SCE_CTRL_LEFT)&&dx!=1){ndx=-1;ndy=0;}else if((dir&SCE_CTRL_RIGHT)&&dx!=-1){ndx=1;ndy=0;}}
            if(now_ms()-last_step>=(unsigned long long)speed_ms){step_game();last_step=now_ms();}}
        else if(state==PAUSED){if(pressed&SCE_CTRL_CROSS)state=PLAYING;else if(pressed&SCE_CTRL_CIRCLE)state=MENU;}
        else if(state==GAMEOVER||state==WIN){if(pressed&SCE_CTRL_CROSS)start_game(boss_mode);else if(pressed&SCE_CTRL_CIRCLE)state=MENU;}
        draw_game();sceKernelDelayThread(10000);
    }
    vita2d_fini();sceKernelExitProcess(0);return 0;
}
