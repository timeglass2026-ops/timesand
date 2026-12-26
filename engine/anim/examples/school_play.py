import sys,time
sys.path.insert(0,__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..'))
import cairo
from anim import film, text
from anim.film import Film,_bufs
text.ensure_fonts()
N1="Nineteen eighty-one. Her first school play."; N2="She looked at that seat the whole play."
HUG={"lx":-.170,"ly":.165,"rx":.170,"ry":.165}
S1={"name":"the play","dur":4.17,"keep":True,"narration":N1,"sub_gold":["first"],"grain":.012,"vignette":.5,"cine":False,"vfx":[],
 "set":{"name":"school_play","len":4.4,"curtain":[[0,.02],[.25,.02],[2.05,1,"inout"]],"spot":[[0,0],[1.15,0],[1.5,1,"out"]],"flash":[3.38],
  "act":[[-1,dict(HUG,face="scared",eye=0.0,open=0.0,shrug=.8,yaw=-8,nod=10,dip=.012)],
         [1.45,{"eye":1.0,"yaw":10,"nod":4,"tilt":5}],
         [1.95,{"face":"hopeful","yaw":-16,"shrug":.25,"lx":-.20,"ly":.12,"tilt":-2,"rx":.185,"ry":.15}],
         [2.62,{"face":"grin","yaw":0,"tilt":-7,"eye":1.0,"rx":.225,"ry":-.20,"lx":-.21,"ly":.17,"up":.022,"shrug":0,"px":-.012,"lean":-4,"dip":0}],
         [3.68,{"face":"hopeful","yaw":-20,"nod":14,"gx":-1,"up":0,"tilt":2,"rx":.20,"ry":-.09,"lean":0}]],
  "waves":[["r",2.82,4.6,1.9,.070]],"blinks":[1.78,3.62]},
 "camera":{"drift":.5,"keys":[[0,[540,905],1.04],[4.17,[540,985],1.30,"sine_inout"]]},
 "text":[{"t":.95,"dur":1.75,"big":"1981","sub":"SHE WAS SEVEN","y":520,"size":150}]}
S2={"name":"she looks","tail":-.12,"dur":2.66,"keep":True,"narration":N2,"sub_gold":["the","whole"],"grain":.012,"vignette":.55,"cine":False,"vfx":[],
 "set":{"name":"school_play","len":4,"curtain":1,"spot":1,"focus":[[0,0],[1.35,0],[2.15,1,"inout"]],"crowd":{"mom":[[0,0],[1.35,0],[2.1,1]]},
  "act":[[-1,{"face":"hopeful","yaw":-20,"nod":14,"gx":-1,"tilt":2,"rx":.20,"ry":-.09,"lx":-.21,"ly":.17}],
         [.12,{"yaw":14,"gx":1,"nod":12}],
         [.62,{"yaw":0,"gx":0,"gy":6,"nod":22,"tilt":4}],
         [1.05,{"face":"sad","open":0,"rx":.215,"ry":.08},.4],
         [1.45,{"slump":1.0,"rx":.175,"ry":.245,"lx":-.175,"ly":.245,"nod":27,"tilt":9,"dip":.012},.5]],
  "waves":[["r",-.6,.75,1.7,.045]],"blinks":[[.60,.17],[1.62,.30]],
  "kids":{"tree":[[-1,{"face":"smile","yaw":34,"lx":-.31,"ly":.03,"rx":.31,"ry":.03}],[1.5,{"face":"worried","nod":8,"yaw":42}]],
          "moon":[[-1,{"face":"smile","yaw":-6,"tilt":6}],[1.7,{"yaw":-36,"face":"worried"}]]}},
 "camera":{"drift":.5,"keys":[[0,[540,985],1.62],[1.0,[540,1000],1.66,"sine_in"],[2.66,[540,1042],1.77,"sine_out"]]},
 "text":[{"t":1.55,"dur":1.6,"box":"SHE KEPT LOOKING.","gold":["LOOKING."]}]}
SPEC={"format":"film","title":"x","seed":41,"palette":"rose","silent":True,"tight":False,"shots":[S1,S2],"cine":False}
def make():
    f=Film(SPEC,voice=False)
    # word times read off the old film's captions
    f.shots[0].v_at=1.05; f.shots[0].word_times=[("Nineteen",0,.5),("eighty-one.",.5,1.2),("Her",1.62,1.83),("first",1.83,2.2),("school",2.2,2.56),("play.",2.56,2.95)]; f.shots[0].voice_len=2.95
    f.shots[1].v_at=.06; f.shots[1].word_times=[("She",0,.2),("looked",.2,.5),("at",.5,.6),("that",.6,.85),("seat",.85,1.15),("the",1.15,1.3),("whole",1.3,1.68),("play.",1.68,2.05)]; f.shots[1].voice_len=2.05
    return f
if __name__=="__main__":
    a,b,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
    import subprocess
    f=make(); bf=_bufs()
    p=subprocess.Popen("ffmpeg -y -v error -f rawvideo -pix_fmt bgra -s 1080x1920 -r 60 -i - -c:v libx264 -preset fast -crf 12 -threads 1 -pix_fmt yuv420p -vf scale=out_color_matrix=bt709:out_range=tv -colorspace bt709 -color_primaries bt709 -color_trc bt709".split()+[out],stdin=subprocess.PIPE)
    for i in range(a,b):
        s=f.render_frame(i,bf); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
