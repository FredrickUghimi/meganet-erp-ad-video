from PIL import Image, ImageDraw, ImageFont
import subprocess, os
W,H=1280,720
F="/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
R="/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"
if not os.path.exists(F):
    import glob; F=R=glob.glob("/usr/share/fonts/**/Inter*.otf",recursive=True)[0]
def f(s,b=False): return ImageFont.truetype(F if b else R,s)
NAVY=(15,35,70); BLUE=(37,99,235); INK=(30,41,59); MUTED=(100,116,139); BG=(248,250,252); GREEN=(22,163,74); WHITE=(255,255,255)
def base(title,kicker):
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    d.rectangle([0,0,W,8],fill=BLUE)
    d.text((70,50),kicker.upper(),font=f(22,True),fill=BLUE)
    d.text((70,86),title,font=f(46,True),fill=NAVY)
    d.text((70,H-50),"Mega-Net ERP Cloud  ·  Payroll",font=f(20),fill=MUTED)
    return im,d
def card(d,x,y,w,h,fill=WHITE):
    d.rounded_rectangle([x,y,x+w,y+h],radius=18,fill=fill,outline=(226,232,240),width=2)
def row(d,x,y,w,label,val,bold=False,color=INK):
    d.text((x,y),label,font=f(30,bold),fill=color); 
    t=d.textlength(val,font=f(30,True)); d.text((x+w-t,y),val,font=f(30,True),fill=color)
def caption(d,text):
    d.text((70,H-110),text,font=f(26),fill=MUTED)
scenes=[]
# 1 title
im=Image.new("RGB",(W,H),NAVY); d=ImageDraw.Draw(im)
d.text((90,230),"Payroll with PAYE",font=f(78,True),fill=WHITE)
d.text((90,325),"and pension, made simple",font=f(78,True),fill=WHITE)
d.text((90,460),"A walkthrough in Mega-Net ERP Cloud",font=f(34),fill=(147,197,253))
d.text((90,H-70),"Mega-Net Software",font=f(24,True),fill=(203,213,225))
scenes.append(("s1",im,6))
# 2 rules
im,d=base("Start with your rules","Step 1")
for i,(t,s,c) in enumerate([("Nigeria Standard","PAYE bands, 8% / 10% pension, rent relief",BLUE),("No Statutory Deductions","Staff are paid exactly what you set",MUTED),("Custom","Start from standard, change what differs",MUTED)]):
    x=70+i*390; card(d,x,200,360,260); d.rectangle([x,200,x+360,212],fill=c)
    d.text((x+24,240),t,font=f(26,True),fill=NAVY)
    # wrap
    words=s.split(); line=""; y=300
    for w_ in words:
        if d.textlength(line+" "+w_,font=f(24))>310: d.text((x+24,y),line,font=f(24),fill=INK); y+=34; line=w_
        else: line=(line+" "+w_).strip()
    d.text((x+24,y),line,font=f(24),fill=INK)
d.text((70,500),"Switch PAYE or pension off for the whole business, or exempt one employee.",font=f(28),fill=INK)
caption(d,"Rules are yours to edit. Verify the figures with your accountant.")
scenes.append(("s2",im,11))
# 3 pay setup
im,d=base("Set up each employee's pay","Step 2")
card(d,70,190,560,380)
d.text((98,210),"Pay for Ada",font=f(32,True),fill=NAVY)
y=270
for l,v in [("Basic salary","₦200,000"),("Housing allowance","₦50,000"),("Transport allowance","₦30,000"),("Other allowances","₦20,000")]:
    row(d,98,y,504,l,v); y+=52
d.line([98,y+4,602,y+4],fill=(226,232,240),width=2)
row(d,98,y+20,504,"Monthly gross","₦300,000",True,BLUE)
card(d,670,190,540,380)
d.text((698,210),"Also on the form",font=f(32,True),fill=NAVY)
y=270
for t in ["Declared annual rent: ₦1,200,000","National Housing Fund: yes","Custom pay items (overtime, loans)","Exempt from deductions: no"]:
    d.ellipse([698,y+10,712,y+24],fill=BLUE); d.text((728,y),t,font=f(26),fill=INK); y+=62
caption(d,"Everything here is monthly except rent, which is a yearly figure.")
scenes.append(("s3",im,11))
# 4 paye
im,d=base("How PAYE is worked out","Step 3")
card(d,70,190,700,400)
y=215
for l,v,b in [("Yearly gross (₦300,000 × 12)","₦3,600,000",0),("Less employee pension","− ₦268,800",0),("Less NHF","− ₦60,000",0),("Less rent relief (20% of rent)","− ₦240,000",0),("Taxable income","₦3,031,200",1)]:
    row(d,98,y,644,l,v,b); y+=56
d.line([98,y-10,742,y-10],fill=(226,232,240),width=2)
d.text((98,y+6),"Tax for the year: ₦335,616",font=f(30,True),fill=NAVY)
d.text((98,y+52),"÷ 12 months",font=f(28),fill=MUTED)
card(d,810,190,400,400,fill=NAVY)
d.text((840,235),"PAYE each month",font=f(28),fill=(147,197,253))
d.text((840,290),"₦27,968",font=f(66,True),fill=WHITE)
d.text((840,400),"First ₦800,000 is tax-free,",font=f(24),fill=(203,213,225))
d.text((840,436),"then 15%, 18%, 21%,",font=f(24),fill=(203,213,225))
d.text((840,472),"23% and 25% in bands.",font=f(24),fill=(203,213,225))
scenes.append(("s4",im,14))
# 5 pension
im,d=base("Pension, split fairly","Step 4")
card(d,70,190,1140,150)
d.text((98,215),"Pensionable pay (basic + housing + transport)",font=f(30),fill=INK)
d.text((98,265),"₦280,000 a month",font=f(46,True),fill=NAVY)
card(d,70,370,555,200); card(d,655,370,555,200)
d.text((98,395),"Employee pays 8%",font=f(30),fill=INK); d.text((98,450),"₦22,400",font=f(64,True),fill=BLUE)
d.text((683,395),"Employer adds 10%",font=f(30),fill=INK); d.text((683,450),"₦28,000",font=f(64,True),fill=GREEN)
caption(d,"Which pay counts as pensionable is part of your rules, so you can change it.")
scenes.append(("s5",im,11))
# 6 payslip
im,d=base("Run payroll, check the payslip","Step 5")
card(d,70,190,600,400)
d.text((98,210),"Payslip · Ada · January 2026",font=f(28,True),fill=NAVY)
y=270
for l,v,c in [("Gross pay","₦300,000",INK),("Pension","− ₦22,400",INK),("NHF","− ₦5,000",INK),("PAYE","− ₦27,968",INK)]:
    row(d,98,y,544,l,v,False,c); y+=52
d.line([98,y+4,642,y+4],fill=(226,232,240),width=2)
row(d,98,y+22,544,"Net pay","₦244,632",True,GREEN)
card(d,710,190,500,400)
d.text((738,210),"Then approve the run",font=f(30,True),fill=NAVY)
y=270
for t in ["Posts to your accounts for you","PAYE schedule for the tax office","Pension schedule for your PFA","Payslips as PDF for every employee"]:
    d.ellipse([738,y+10,752,y+24],fill=BLUE)
    words=t.split(); d.text((768,y),t,font=f(24),fill=INK); y+=66
caption(d,"No accounting knowledge needed. The journal entries are done behind the scenes.")
scenes.append(("s6",im,12))
# 7 close
im=Image.new("RGB",(W,H),NAVY); d=ImageDraw.Draw(im)
d.text((90,230),"Payroll that fits your business",font=f(64,True),fill=WHITE)
d.text((90,330),"Federal, state, private or small and informal.",font=f(34),fill=(147,197,253))
d.text((90,420),"Always confirm rates and reliefs with your accountant.",font=f(28),fill=(203,213,225))
d.text((90,H-110),"meganetsoftware.com.ng",font=f(30,True),fill=WHITE)
d.text((90,H-65),"WhatsApp +234 703 568 2478",font=f(24),fill=(203,213,225))
scenes.append(("s7",im,6))
for n,im,dur in scenes:
    im.save(f"{n}.png")
    tmp=f"{n}.tmp.mp4"
    vf=f"format=yuv420p,loop=-1:1,trim=duration={dur},fade=t=in:st=0:d=0.5,fade=t=out:st={dur-0.5}:d=0.5"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate","30","-i",f"{n}.png","-vf",vf,"-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-r","30",tmp],check=True)
    os.rename(tmp,f"{n}.mp4")
open("list.txt","w").write("".join(f"file '{n}.mp4'\n" for n,_,_ in scenes))
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i","list.txt","-c","copy","payroll_paye_pension_tutorial.tmp.mp4"],check=True)
os.rename("payroll_paye_pension_tutorial.tmp.mp4","payroll_paye_pension_tutorial.mp4")
