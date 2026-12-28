#pragma once
typedef struct { unsigned char* pixels; int* delays; int width,height,frames,frame; float clock; } StudioGif;
int studio_gif_open(StudioGif*,const char*);
int studio_gif_step(StudioGif*,float);
void studio_gif_close(StudioGif*);
