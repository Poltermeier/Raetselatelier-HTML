"""Grid-edge drawing for loops, number pairs and numbered plate paths."""
from collections import Counter
import math

from .line_ui import LineUI
from .ray_ui import RayUI
from .track_ui import TrackUI

INK,ACCENT,PAPER='#233a32','#27644c','#fffef9'


class RouteUI(LineUI,RayUI,TrackUI):
    def render_routes(self):
        v=self.puzzle.view
        rows,cols=v['rows'],v['cols'];track=v['mode']=='gleisbau'
        left,top,step=self.route_geometry=(24,34,50 if rows==6 else 39) if track else (9,9,50) if v['mode']=='lichtstrahl' else (28,28,65)
        self.route_drag_active=False
        self.route_segments={}
        self.init_lines()
        owner={k:i for i,g in enumerate(v.get('regions',[])) for k in g}
        for r in range(rows):
            for c in range(cols):
                x,y=left+c*step,top+r*step;k=f'{r},{c}'
                self.canvas.create_rectangle(x,y,x+step,y+step,fill=PAPER,
                    outline='#8ea797' if v['mode'] in ('contact','abknicker','lichtstrahl') else '#d7dfd5',tags=('route-cell',))
                if owner:
                    for other,segment in ((f'{r-1},{c}',(x,y,x+step,y)),(f'{r},{c-1}',(x,y,x,y+step))):
                        if owner.get(other)!=owner[k]:
                            self.canvas.create_line(*segment,width=2.5,fill=INK,tags=('road-region',))
        if owner:
            self.canvas.create_line(left+cols*step,top,left+cols*step,top+rows*step,left,top+rows*step,
                width=2.5,fill=INK,tags=('road-region',))
        offset=0 if v['mode']=='slitherlink' else .5
        for key,a,b in v['edges']:
            r,c=map(int,a.split(','));rr,cc=map(int,b.split(','))
            segment=(left+(c+offset)*step,top+(r+offset)*step,left+(cc+offset)*step,top+(rr+offset)*step)
            self.route_segments[key]=segment
            if key not in self.puzzle.givens:self.register_click_value(key)
            if v['mode'] not in ('slitherlink','gleisbau','lichtstrahl'):
                self.canvas.create_line(*segment,fill='#d0dbd2',dash=(2,6),tags=('route-guide',))
        if v['mode']=='slitherlink':
            for r in range(rows+1):
                for c in range(cols+1):
                    x,y=left+c*step,top+r*step
                    self.canvas.create_oval(x-2,y-2,x+2,y+2,fill=INK,outline='',tags=('route-label',))
        for key,label in v['labels'].items():
            r,c=map(int,key.split(','));x,y=left+(c+.5)*step,top+(r+.5)*step
            if v['mode']=='lichtstrahl':
                self.canvas.create_rectangle(x-step/2,y-step/2,x+step/2,y+step/2,fill=INK,outline='#8ea797',
                                             tags=('route-label','ray-clue-cell',f'ray-clue:{key}'))
            if v['mode']=='numberlink':
                self.canvas.create_oval(x-17,y-17,x+17,y+17,fill=PAPER,outline=INK,width=1.5,tags=('route-label',))
            self.canvas.create_text(x,y,text=str(label),fill='white' if v['mode']=='lichtstrahl' else INK,
                                    font=('Helvetica',18,'bold'),tags=('route-label',))
        for filled,name in ((True,'black_circles'),(False,'white_circles')):
            for key in v.get(name,[]):
                r,c=map(int,key.split(','));x,y=left+(c+.5)*step,top+(r+.5)*step
                self.canvas.create_oval(x-21,y-21,x+21,y+21,fill='#76b9e9' if filled else PAPER,outline=INK,width=2,
                                        tags=('route-circle','filled-circle' if filled else 'white-circle'))
        for key in v.get('plates',[]):
            r,c=map(int,key.split(','));x,y=left+(c+.5)*step,top+(r+.5)*step
            self.canvas.create_oval(x-18,y-18,x+18,y+18,fill='#76b9e9',outline=INK,width=2,
                                    tags=('route-label','contact-plate',f'contact-plate:{key}'))
        for i,total in v.get('region_clues',{}).items():
            r,c=map(int,min(v['regions'][i]).split(','))
            self.canvas.create_text(left+c*step+7,top+r*step+7,text=str(total),anchor='nw',fill=INK,
                font=('Helvetica',11,'bold'),tags=('route-label','road-clue'))
        if track:self.render_track_extras()
        margin=28
        if self.is_rays():self.render_ray_extras();margin=9
        self.canvas.configure(scrollregion=(0,0,left+cols*step+margin,top+rows*step+margin),cursor='crosshair')
        self.canvas.bind('<Button-1>',self.start_route_drag)
        self.canvas.bind('<B1-Motion>',self.drag_route)
        self.canvas.bind('<ButtonRelease-1>',self.finish_route_drag)
        self.canvas.bind('<Motion>',self.hover_route)
        self.canvas.bind('<Leave>',lambda event:self.canvas.delete('route-hover'))
        self.paint_routes()

    def link_at(self,x,y):
        """The free link closest to a position on the canvas."""
        candidates=[]
        for key,(a,b,c,d) in self.route_segments.items():
            if key in self.puzzle.givens:continue
            t=((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2)
            if .12<=t<=.88:
                distance=(x-a-t*(c-a))**2+(y-b-t*(d-b))**2
                if distance<=20**2:candidates.append((distance,key))
        return min(candidates)[1] if candidates else None

    def hit_route(self,event):
        return self.link_at(self.canvas.canvasx(event.x),self.canvas.canvasy(event.y))

    def start_route_drag(self,event):
        if self.busy or self.showing_solution:
            return
        if self.is_rays() and not self.note_mode:
            self.start_ray_drag(event);return
        self.start_line_drag(event)
        if self.route_drag_active and self.note_mode:
            if self.is_track():self.note_track(start=True)
            else:
                self.route_drag_value=None
                self.note_links(self.line_pointer,self.line_pointer)

    def note_links(self,before,after):
        """Cross out every link between two pointer positions. The first one decides between setting and clearing."""
        left,top,step=self.route_geometry
        parts=max(1,math.ceil(max(abs(b-a) for a,b in zip(before,after))*8))
        for i in range(1,parts+1):
            row,col=(a+(b-a)*i/parts-self.line_shift for a,b in zip(before,after))
            key=self.link_at(left+col*step,top+row*step)
            if key is None:continue
            variable=self.note_vars[key]
            if self.route_drag_value is None:self.route_drag_value='' if variable.get() else 'x'
            if variable.get()!=self.route_drag_value:variable.set(self.route_drag_value)

    def drag_route(self,event):
        if not getattr(self,'route_drag_active',False):
            return
        if self.is_rays() and not self.note_mode:
            self.drag_rays(event)
        elif self.note_mode and not self.is_track():
            before=self.line_pointer
            self.line_pointer=self.line_position(event)[1]
            self.note_links(before,self.line_pointer)
        elif self.drag_line(event):
            if self.note_mode:self.note_track()
            else:self.lay_line()

    def finish_route_drag(self,event=None,*,cancel=False):
        if not getattr(self,'route_drag_active',False):
            return
        rays=self.is_rays() and not self.note_mode
        if not cancel:
            if rays:
                if not self.ray_moved:self.tap_ray()
            elif self.is_track():self.finish_track_tap()
            elif not self.note_mode:self.finish_line_tap()
        self.route_drag_active=False
        if cancel:
            self.updating=True
            for key,value in self.route_drag_before['values'].items():self.vars[key].set(value)
            for key,value in self.route_drag_before['notes'].items():self.note_vars[key].set(value)
            self.updating=False
        self.on_change()
        if rays and not cancel and self.ray_message:self.status.configure(text=self.ray_message,foreground=INK)

    def hover_route(self,event):
        self.canvas.delete('route-hover')
        if self.busy or self.showing_solution or self.is_track() or self.is_rays() and not self.note_mode:
            return
        key=self.hit_route(event)
        if key is not None:
            self.canvas.create_line(*self.route_segments[key],fill='#a3c6aa',width=9,tags=('route-hover',))
            if self.canvas.find_withtag('route-label'):
                self.canvas.tag_lower('route-hover','route-label')

    def paint_routes(self):
        self.canvas.delete('route-mark')
        self.canvas.delete('route-hover')
        for key,value in self.puzzle.givens.items():
            if value and key in self.route_segments:
                self.canvas.create_line(*self.route_segments[key],fill='#175ba2',width=5,capstyle='round',
                    tags=('route-mark','route-line','route-given',f'route-given:{key}'))
        for key,var in self.vars.items():
            a,b,c,d=self.route_segments[key]
            tags=('route-mark',f'route-mark:{key}')
            if var.get()=='1':
                self.canvas.create_line(a,b,c,d,fill=ACCENT,width=7 if self.is_rays() else 4,capstyle='round',tags=tags+('route-line',))
            elif self.note_vars[key].get() and not self.showing_solution:
                x,y=(a+c)/2,(b+d)/2
                for direction in (-1,1):
                    self.canvas.create_line(x-6,y-6*direction,x+6,y+6*direction,fill='#7a877d',width=2,tags=tags+('route-cross',))
        if self.is_track():self.paint_track_extras()
        if self.is_rays():self.paint_ray_extras()
        else:self.paint_line_pointer()
        if self.canvas.find_withtag('route-label'):self.canvas.tag_raise('route-label')

    def on_routes_change(self):
        self.paint_routes()
        if self.note_mode:
            self.hide_success();self.dismiss_error();self.note_status();return
        values=self.puzzle.givens|{k:int(var.get() or 0) for k,var in self.vars.items()}
        selected=[(a,b) for key,a,b in self.puzzle.view['edges'] if values[key]]
        degree=Counter(node for pair in selected for node in pair)
        mode=self.puzzle.view['mode']
        if mode in ('numberlink','contact'):
            v=self.puzzle.view
            terminals=set(v['labels'])|set(v.get('plates',[]))
            satisfied=sum(degree[f'{r},{c}']==(1 if f'{r},{c}' in terminals else 2)
                for r in range(v['rows']) for c in range(v['cols']))
            ready=satisfied==v['rows']*v['cols']
            progress=f'{satisfied} von {v["rows"]*v["cols"]} Feldern verbunden.'
        elif mode=='abknicker':
            v=self.puzzle.view;total=v['rows']*v['cols']
            count=sum(degree[f'{r},{c}']==2 for r in range(v['rows']) for c in range(v['cols']))
            ready=count==total
            progress=f'{count} von {total} Feldern im Rundweg.'
        elif mode=='lichtstrahl':
            v=self.puzzle.view;free={f'{r},{c}' for r in range(v['rows']) for c in range(v['cols'])}-set(v['labels'])
            count=sum(degree[k]>0 for k in free)
            ready=count==len(free) and all(degree[k]>0 for k in v['labels'])
            progress=self.ray_status() or f'{count} von {len(free)} leeren Feldern von Strahlen erreicht.'
        elif mode=='gleisbau':
            ready,progress=self.track_progress(values)
        else:
            ready=bool(selected) and all(d==2 for d in degree.values())
            progress=f'{len(selected)} Wegstücke gezeichnet · schließe den Rundweg.'
        if not ready or getattr(self,'route_drag_active',False):
            self.hide_success(reset=True);self.dismiss_error(reset=True)
            self.status.configure(text=progress,foreground=INK);return
        state,wrong=self.puzzle.check(values)
        if state=='correct':self.show_success()
        else:self.show_error_count(len(wrong))
