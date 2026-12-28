// Wallpaper-only display calibration. Coordinates are mm or logical pixels;
// native surface sizes, cursor paths and the compositor layout never change.
static float displayContentHeight=680;
static Rectangle displaySaveButton,displayCards[32];
static int DisplayEditor(int x,int y,int w){
    int start=y;if(displayDragging<0&&studio_mode()==2)displaySelected=studio_screen();
    UiText(studio_tr("Disposizione dei monitor"),x,y,26,AppTheme.text);y+=36;
    const char* modes[]={studio_tr("Panoramico"),studio_tr("Duplicato"),studio_tr("Un monitor")};int at=studio_mode();int next=Choice(1,x,&y,w,studio_tr("Modalita"),modes,3,at);if(next!=at){studio_set_mode(next);if(next==2)studio_set_screen(displaySelected);}
    if(studio_monitor_count()){
        const char* outputs[32];int count=studio_monitor_count()<32?studio_monitor_count():32;
        for(int i=0;i<count;i++)outputs[i]=studio_monitor(i);
        int chosen=Choice(4,x,&y,w,studio_tr("Display di destinazione"),outputs,count,displaySelected);
        if(chosen!=displaySelected){displaySelected=chosen;studio_set_screen(chosen);}
    }
    Rectangle chart={x,y,w,Clamp(inputClip.height-350,130,200)};ThemePanel(chart,0.03f,12,control);
    UiText(studio_display_physical()?studio_tr("Dimensioni reali · trascina i monitor"):studio_tr("Pixel logici · trascina i monitor"),chart.x+12,chart.y+8,12,muted);
    Rectangle parent=inputClip;
    float clipTop=fmaxf(chart.y,parent.y),clipBottom=fminf(chart.y+chart.height,parent.y+parent.height);
    BeginScissorMode(chart.x,clipTop,chart.width,fmaxf(0,clipBottom-clipTop));
    // Stable transform during a drag keeps the dragged panel under the pointer.
    float minX=1e9,minY=1e9,maxX=-1e9,maxY=-1e9;
    for(int i=0;i<studio_monitor_count();i++){float px,py,pw,ph;if(studio_display_rect(i,&px,&py,&pw,&ph)){minX=fminf(minX,px);minY=fminf(minY,py);maxX=fmaxf(maxX,px+pw);maxY=fmaxf(maxY,py+ph);}}
    if(displaySelected>=studio_monitor_count())displaySelected=0;
    if(displayDragging<0&&studio_monitor_count()){
        displayMapScale=fminf((chart.width-80)/fmaxf(1,maxX-minX),(chart.height-60)/fmaxf(1,maxY-minY));
        displayMapOrigin=(Vector2){chart.x+(chart.width-(maxX-minX)*displayMapScale)/2-minX*displayMapScale,chart.y+(chart.height-(maxY-minY)*displayMapScale)/2-minY*displayMapScale};
    }
    // A dotted calibration field keeps the edges of overlapping displays visible.
    for(int gy=chart.y+36;gy<chart.y+chart.height-6;gy+=16)
        for(int gx=chart.x+12;gx<chart.x+chart.width-8;gx+=16)
            DrawRectangle(gx,gy,2,2,Fade(muted,.2f));
    // Light guides make top/center/bottom relationships visible.
    for(int n=1;n<4;n++)DrawLine(chart.x+12,chart.y+n*chart.height/4,chart.x+chart.width-12,chart.y+n*chart.height/4,Fade(muted,0.12f));
    if(displayDragging>=0){
        if(IsMouseButtonDown(MOUSE_BUTTON_LEFT)&&!applying){
            Vector2 mouse=GetMousePosition();
            float snap=(IsKeyDown(KEY_LEFT_ALT)||IsKeyDown(KEY_RIGHT_ALT))?0:8/fmaxf(0.001f,displayMapScale);
            studio_display_move(displayDragging,displayDragPosition.x+(mouse.x-displayDragMouse.x)/displayMapScale,displayDragPosition.y+(mouse.y-displayDragMouse.y)/displayMapScale,snap);
            SetMouseCursor(MOUSE_CURSOR_RESIZE_ALL);
        }else displayDragging=-1;
    }
    for(int i=0;i<studio_monitor_count();i++){
        float px,py,pw,ph;if(!studio_display_rect(i,&px,&py,&pw,&ph))continue;
        Rectangle r={displayMapOrigin.x+px*displayMapScale,displayMapOrigin.y+py*displayMapScale,pw*displayMapScale,ph*displayMapScale};
        if(i<32)displayCards[i]=r;
        bool hot=Hot(r,!applying)&&CheckCollisionPointRec(GetMousePosition(),chart);
        bool selected=displaySelected==i;
        float radius=Corners(r,7);
        DrawRectangleRounded(r,radius,10,selected||hot?controlHover:surface);
        DrawRectangleRoundedLinesEx(r,radius,10,selected?2:1,selected?AppTheme.border:muted);
        if(selected&&r.width>40)DrawRectangleRounded((Rectangle){r.x+r.width/2-14,r.y+r.height-7,28,3},1,6,AppTheme.border);
        if(r.width>50&&r.height>28){
            const char* title=TextFormat("%d · %s",i+1,studio_monitor_name(i));
            int size=r.width<130?12:15;
            TextLines(title,r.x+8,r.y+r.height/2-8,r.width-16,size,1,AppTheme.text);
            if(r.height>110)TextLines(studio_display_info(i),r.x+12,r.y+r.height/2+16,r.width-24,12,2,muted);
        }
        if(hot){
            SetMouseCursor(MOUSE_CURSOR_RESIZE_ALL);
            if(IsMouseButtonPressed(MOUSE_BUTTON_LEFT)){
                displaySelected=displayDragging=i;displayDragMouse=GetMousePosition();displayDragPosition=(Vector2){px,py};
                if(studio_mode()==2)studio_set_screen(i);
            }
        }
    }
    EndScissorMode();BeginScissorMode(parent.x,parent.y,parent.width,parent.height);
    if(!studio_monitor_count())UiText(studio_tr("Nessun monitor disponibile"),x+24,y+90,18,muted);
    y+=chart.height+12;
    if(studio_monitor_count()){
        y+=TextLines(studio_monitor(displaySelected),x,y,w,14,3,AppTheme.text)+8;
        float px,py,pw,ph;studio_display_rect(displaySelected,&px,&py,&pw,&ph);
        UiText(TextFormat(studio_display_physical()?studio_tr("Posizione: %.1f, %.1f mm · dimensioni rilevate del pannello"):studio_tr("Posizione: %.0f, %.0f px logici"),px,py),x,y,13,muted);y+=20;
    }
    y+=TextLines(studio_tr("Trascina i monitor come sulla scrivania. Cambia solo il panorama dello sfondo."),x,y,w,13,2,muted)+8;
    const char* basis[]={studio_tr("Pixel logici"),studio_tr("Dimensioni reali")};at=studio_display_physical();next=Choice(2,x,&y,w,studio_tr("Misurazione"),basis,2,at);if(next!=at){studio_display_basis(next);displayDragging=-1;}
    const char* align[]={studio_tr("Trascina liberamente"),studio_tr("Allinea in alto"),studio_tr("Al centro"),studio_tr("In basso"),studio_tr("Posizioni rilevate")};next=Choice(3,x,&y,w,studio_tr("Allineamento"),align,5,0);if(next>0){if(next==4)studio_display_basis(studio_display_physical());else studio_display_align(next-1);displayDragging=-1;}
    const char* error=studio_display_error();
    TextLines(*error?error:studio_display_dirty()?studio_tr("Modifiche da salvare. Alt disattiva l'aggancio."):studio_display_active()?studio_tr("Disposizione salvata. Trascina per modificare."):studio_tr("Salva per usare le dimensioni reali nel panorama."),x,y,w,13,2,*error?(Color){236,133,140,255}:muted);y+=28;
    displaySaveButton=(Rectangle){x,y,212,36};
    if(Button(displaySaveButton,studio_current()>=0?studio_tr("Salva e applica"):studio_tr("Salva disposizione"),true,!applying&&!*error)){
        if(studio_display_save()){snprintf(notice,sizeof(notice),"Disposizione dei monitor salvata.");if(studio_current()>=0)applying=studio_start(studio_current(),0);}
    }
    if(Button((Rectangle){x+224,y,116,36},studio_tr("Annulla"),false,!applying&&studio_display_dirty())){studio_display_revert();displayDragging=-1;}
    displayContentHeight=y-start+48;return displayContentHeight;
}
