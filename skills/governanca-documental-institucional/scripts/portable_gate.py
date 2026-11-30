#!/usr/bin/env python3
"""Gate portátil: recupera os 3 scripts originais verificados e executa run_gate.py.

Um único arquivo de texto pode ser recuperado como recurso de Skill, copiado
integralmente para ambiente Python e executado, sem internet ou bibliotecas extras.
O hash verifica integridade dos bytes, NÃO autoria nem assinatura criptográfica.
"""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

CORE_SHA256 = {'audit_docx.py': 'dc9b1be05d71b2c3abd8d02cae66db1e141bedd3d323b4fc133fad4c75c8bafb', 'verify_gate_evidence.py': '0039bddf6b618dacbcaa298fad8b8bb2fdbe268eebebfe49b483d1942e7d917c', 'run_gate.py': '8a2eb5b06339f54af0089b4b0dcf78f16d04cc356e0fd8452cc566f118a4705e'}
ZIP_SHA256 = 'd6b0a3e66910781ae5c2ae2ace7bcc97dc385564c2d60689c8d6a45001eed82f'
PAYLOAD_B85 = (
    'P)h>@6aWAK2mk;8AzVTtNNS};006J)000dD003ciWNCC?WN%}5E^v9xecO`TMwZ}veFY@#1c)vct5~+xGD}cLxg^_~R!bU5)9&38n*kDF5h@UX0kAGASH%3o'
    'PQ<>hXCEedBm6WwFa277GGDUil2=?v%689g$BbMA5}7AYo;-Q(`QYCEsx0=Wak?L+7fya%Ewc2po%{FiAFsl=%8EE}!l;UhWt`sqR95jUa3bgR@tc$9$1mWG'
    '^YqoppY~t9`qLj?40d*2-u<u4DOXcySFK{_ET|%<jFxx*lEQ~s--**QkM8~zTV2HEDoFayMUcc{z|Z2eiq484asKr7X@3WQ6?qX=;w=nTMaw*aPD>|^mhh{j'
    'KQkv-PU8rgJF_e;SIaoe3a9s7R)qWbkMmtL^#%;wG7IB5P69qEzF)-`)GvHn1Yt11dGEx_JS!@AeU=AB8Oh(XEJ>nS6~hSf(IO}pNj#N5Ka^RzGcU5GlLr;P'
    'aKww(@KZJ_REK$1##g!Vs;r9DtWv+O)i@vHd>$w2!>eU7h^iur2G5dc39!F|zn!3Tp1s@I`Ofhj_hwO5`DlN?oGqedP!6&@O5v+{RxE=Geimo@mw=eO$YxPl'
    '#_8EI**`ouc(}g|;`G+tIo`69um~=jU++9{PTo!4O_SHfS3wy$y=NzXINtm0w-5K9zkTH#e)+}0fj4q4qQaSHDXt)_Wth#%{g<!a9lxEtdv@~j`N{Fy!7?1|'
    'y!-0K>o=3P&;H>bpS?VJ24MBvYMQ*Qu9L{^JNS40x)6W8f-aLF$6wPpjQ>a!=Jt0S_@DafO?LTJkcMyLkFo=Le3B)#$KT<9Kg^8pPogAwn+G$Pv1s!=4aHwy'
    '0Xn0i#9!q?K70{eXRE5#!yf_(?~5!u7k|DkP8LCW7P+37@tfn9zlYi0q`@*8!Nv%qE5KI4fAt-F41WXRu9i^&JECVJ%DaU{cm*IWf#6`r#22`Yaamr!F8a7l'
    'a2e$Te8oF|57y!8$VqXl-2KJcoUkVcJFlCdF<5ONxjCWMIgg_JWpq{1A1~q*Ry+^RqOXc5IR7ew&m(7Ez}EoCC2ZZx6QGJBOC0D39+j&cm_S+Lhc8#lDPY;j'
    'zY5{SB6O-?TB;Vut1A2UI$uO->6`<r$<9{}lKFQ<kUJR=$2`d{U$4?x<y08~!aoA|4%an$`po$IrGrG|1mTBOS-pwR78R_vQ>H=wF8ij4;ZG(7ToOcR1v3PC'
    '69nQc<D$q4_yqQ+22qfx^I_&-`=@ciEQNj@C-GT|`<Z@Cv#WPFDnq}j5`g!`MdF0<#d8=ioilO^L=kiX|H%~<4az);tDZ+>@H)t&#MyhoyA8N^6)b~vk>R$>'
    ';Zauhp$A^%-#TFcAB07g#vjGPe>QmN^r|?|fHlwIIKYWS#Rc$7V5)Cky?8cx`|iKKc=i@)!hMO{A#q2rPmkg3fbHiD4?H09Z=)atybS5p3DDKFi1FnYgD*VZ'
    'Ajbb>>%)5ML!+zD>MswVtJ|HOoiLg^Nj3|TUKN~qBkCNEkyQa`4$cMzBgehPZ@kmJ;aGfwSf6C`UYdoG{h8|yK4fv)i;@90a)9Dpmk1v)3p9^k3}QI0df)B3'
    'mFsx};N@}N^F+@;>EQ%PaRNt5RrWs0?z0St1MqfBKe0o(jXn<WuOu#E8Al2~@thhAqBJZo<7&}!2f&hD&jH@WZ^{Zs;CDFUzH5B0#yrKgV;K3_y8)h92yS}T'
    '`#3;Id-&4xcEo_(4KRik(k6`u6Rr?Q>PvTD1TnDtKL*JvdWO{BYkmqFti+Sr^-TOyKLS^0Q8g)%v?t3T@8O$1G{b{WOk{dJf!*hu2l4<u3|2`M#<Qx2I8(sm'
    '_fA|oFS9f<0HywVZiG-0&&C1E$ug$X5T6j_{MdrK`ASU1n2xcWr9{(U4tyd=5~L9N)?Am8CR7e!?&|&X(C8Ru0&VPtBs`qL<MANK;cO0jrKiV@!#;>Gcwjgs'
    '%ry#o)E=pHSpsLUXex=)9yIoxC(f`&Ep<$VE7(0VVDDm);?QkuUjo8?j;xP_EfmL4$^x-4$($R2?Ot&UPXHyr@0}Yt{4EFtAEUAx#}dDY3!L5Q!MHJ7YnqZB'
    'Fsy=$_PF0Ze^y3O>LYmwl;Ce%4Ezsv4NIb^3D*e`D&N6Ru@kt<QJoU7U+xvVq&Bo-^bC#!T6LrhTy~UX)KK^`E~$H)c7fyg_*Q+U&jy=dkTvNJh(iGX5+nvE'
    'J8+HG0Sxd#1n<?p;UT6L;8T$D!dIyVe%cs$YIV}UQ~UbZAMsK-KhW~uS_DC8=9R`nZc>578WHa(4NeO%(<ADYDU2HOze9u0)-VopgTp}xOvmQmaKiLK(78sU'
    'IPJO1;6qk?4KN{5(+`{oJdac3IsS0Hu^tBx6zDgF!-l58hs*IU9%y}nNiQ{ucSx~x2+@)p@4EC5S9s2Snd=cHz@-&sN)|x9tRV=T>M2YNPYr6!XsoVt;Jvdt'
    'L#O6qNuv22`Se9J0fi&CcOO2fZ#=o-E*GHm&?Z9)GB+Exl+Ri=AHE+1Auz-^)Oc#!f&_AH8y0FCN>Z@5B8^<=4M<bixRvT3s5ZEH*6b#IJmB-%_MP+B-HY4Y'
    'AE3<5&L^;HD9+`JYqcD-HEKsKZ44N?v8n8HribrgEh`UK!w?B28y?jTvM#P^o;a65k&3ezlmU6%fV>~krkT6X^l@@4kLM#)E9uNBl(As_k&XXD={-(YdOs96'
    'A*7der0dfDEzNcMxapJfW9?A?D0vK>Cm$Q^xs9G0_@U(~L3N$1QrLM}auJ1uBEro`3H+qiaRWGa*W(50$R0SDp?-tZkYqvCs{!jd`_7@&9;OGY)#K0hkT{+='
    'gM*rU(JEumdaFs9Gr8g3MrXG`ZATzc<e+Mz2$5I(Z2hEgGxO4Z5^CGA%IcJb)8J>&T2Rj7ctT>oFQAi%rB^@)KpOUo#c^83M#r=@!}jmr;k(XG#9O<k37%iR'
    'Jg*RIVgTfP{HLX7h;xm3k2uY?_=-=xmg9(l5GbJ^1haz8Q=Jo}t>>B1hZ>)L4rahI=UEc=Jm(&>HsjF-=~q)Gb!cs}Xc-7Xh@2Ze9*DXoq2kBzND)eh1R^(('
    'CJvm1{`o1hc;NiQ3cdz~{|ZziG`6jRQrh0o6a?yUfIs?7&2f4Gyc9U-_qg9d*T4G_Kb^*CAvHTLBjmOf(TdzNTjSnuKrQHpk=?cqay)Axu;1pk3}ZAL1HVuh'
    '+prE@`~pv^+A829J*Qurg*ZK;BzhR7$Sx3IuN_ddwZ0W5q~DGl#0qJgvnWZ*BWIQbpwQxRNG-xFVo4#4P+xT5kzncwh=a^_uygY4#fu4^;cU=Jf@x&ibG}3y'
    '%mpg>*5gMlh8%Yh1z}V)Kc8mdwf%MT+Zo8MY~smQMI05*%ji;$1A1s2fB>`XYS8E`$Pop#F{OHl=n?`3qR>3F#a<Go_f;ArSYc2F^f*XjAYU@!07+J>B%5W>'
    'G9^>NNFc9|a}iGkI^~;&;foB3tI+O-k!^NE%|H%P@0uOK0J9)jWEGASKufU}XmF-Sszv=>63Jy#&s*Rua@{p8r|uZv*-w**S6n=6baxhZVaR&7dD>@T`vlaR'
    '&2WU#6qfNE8W9EZr=W-_ic_@5z)8wdG}brBO+Rdmg`;FuG((ay1~VV$Ma1qF-~dJwF@7LS&Nf6zbOw7nFowQW>XrX%D_2MS+HcdVkU8=TrP>g$*6bA(2wF%S'
    'r$-Vpof3vz*>{B!OJ>o!p5xYyn;;JO(pWpA{%6>?v26z_S*U^4_1u?V|Ng1lCkTvVh{l@@;*!{Yk8P{;J4si|p6Au2T%qj?UNDkMm-tOOv!(6TkfQXxBSg9X'
    'YpQv~*S6I4?%%(ElBHzXNA1OVfja(PIV<A4;?rq`)O5rrqJw)fiQx1i4=Z4A1{-a#LtUMqvqkzu*zk0PR>QbTuAOC2oP$uv8xtV8EI~gxkI=0!i$XZ@BJ$NR'
    'VbQvmEOq>2dY)#NXv2qXyq}UQ2#(l&hU7|uidt7xR55VnB0`U(BhF$JZvgbORa64P9TGD{*RO*jAQbH(bmUV}XC-ey5TC<14T@_PqR_)blPgxK=mTBHYfcJ8'
    'xzD!u7K8d2*1quT)~SX}BFx;SUuyFo^z&3a-gkG|ejy&H-%Lbhv4(_5pz+%keKG7L_sJmDJExs>-oMcNL2CLq&V?jjv<<nQ@4LCguS?XR8i<ZvvK#c=A#C@m'
    'K)&t*+w#1=Hgri4s-Fu2QOz$I9=24RgcI13<RI#!=icBxSH8Bt(W@;@Z({3SHMacKnhzNqpzWTPP^8(g^iPqRY;JFH{862OZ8U33D5?Mc*8u=iQv~cY!8{L+'
    '_^X<a!Z2<58nI=+)&6CT{;pVQB(RYn$*NwF7k&K0z{cD+jBd(W(`M0Y)gb4}NMQ2U+UzTTE>;c)-*xNyG-^ZLw!w4X)UmhIskhXjO{b^QpwB&xKK$Q>1$_hI'
    '7r4DN><a5bmFXqHbySpW#06m)x-cCn@`NX3rw%u6(4JTd#&g3sBAp>H0PJC0ZMSJZq654?&sJ&Zw-7|5J+3V_R_jU~Sk0Q&FM8^CT5(Oki?!Zz4Es#)^b;X^'
    'v$O{|R3A3IIJST^biF~6T}B14KCx|k?g6}*Bc&oUo6p6FDE0cv8%e?k%E7Q@XL#oN3JmgOP*2#v^j%g{DU!g8<|aBFd#9t%3{M7#@xYN>M+jxo$38nf7<-1$'
    'r6LxXWN>K9Wm<_dtT!9^h4o?voO*28R6$6)Vv3uV)ZG>11iqqp78Ii0s08skgFj&2CFt7lR~dseO)(Gf185v{j`HruizspOD9IdoVB=d169Fv}hJNB7vS|ju'
    'K|f{_I3HScPpT%s@;X#UQw)xwHzdhLz$FcLHz>Rq9M^+|(}o5A0DqB;G@;Y3^be?q74XxEI)YixE&UtKcJn@aA6Z`Ds2!JAB3J%v8Qze)-mPW+XF;uT4C{G4'
    'aDXeqTTrT4T0CLJM2L9HKnPU;J%UPTTIgWEBiIliHwGZJm8BC`WEabUT%vGL^D6+45PiFKwWbvbEgT2+f4{>XV7ZfoZ3y4fp-D2mC3W001)r9o1pAbdw69O}'
    '`XI7NODD*NV1r%R?ki39Jji(WRLYKeuYgbv1O;dz_l^3MSH89Zo#OoTCt);8f&v<$t;m<>0Kw3=of}ngJrdR>>=8Z5*2mudp#jJ&0?EDi4$ww{BYho1;+efz'
    'Cmb2G{nHu{bVe}aX9`UuOJr+$UmDLXp3zfdG`OvLbI&(WME3L`z3$Da(cEBVM!UL!69JkdGz7c1!F1>n85+(nj+kI`g6;nriD(KDDGT~raTWo`a&ij(y1`Cv'
    'kI2{yN)td%K^)vVnnx5Lh|#k}5ue2vgap%z&!Qy&(XNRI21D^l7JH!cf!heo$)>;@`A>fPz~SgON9~ak!`xstk?4KI8(-><7)cypAh9rW0x2m2r(^{WoZm-L'
    '4ogCTk|=OuI2}UiWOHMrBg73ZGsOd66Td05RWXYcn;$49m$x2-`G#ZA@_EW*FBjH?cK))7Bi9J#A}$cY{<C*75Lhk15h~XB;_YfG--+gZaqt`w6ty<+RbQN2'
    'NBCMw?YVcvYa$<r&a@-Aiu;uv{>dNohi0?~X#0NS2t0BYVd0-<^6=#6a`G^rZ`p`v3J2Je-oZ2!Bh=6)sy=^i^dyfq3P=(frS63oaKEZCWTSJ>IMbeH+MIwJ'
    'E2ND{wsbTYkcohT!Kbj|@T1RAI!TtD_njqfP$mQrprdLws7*%j^&)33M!01Fg;32WuG)9R_QwW%Ck9ANUrs=-Y2H;x@rJ1ceqM_W3oiwy)-bKo88n2!nemec'
    'L|K3YCoFQcdUz68n?i$Z%+71+9vS1t?zJkn{Sa(#(h>mRHrED1Bqxwa>$02P{<D^?uQ&CWBZe+Zx%(|6XgJ}){b`mZy#^pkeEhjw0i+&b=GO2wMlsBm(v;;R'
    'T4C$ab}#|ezUlOOB1B4`^xh-qtjJbCm|ek_WmK7)<az4AQIbY`(0;W{O*<gj_t6j-pDhv$bVhsR_bWIPoLEE-(taUke`NG2f;9Ir>Empbtx6$BvbC=?Bx0w>'
    '!XKP@Aa?L>)Yec>lecm(w9p4EtE3Q%UVb*Mw2Vq~^iO{-0T@HKOvGdg$9f5P0f6vu^Pn{W6KV8$>Ih#8?lJUh0~aCPBmlYMEXXa%yNVzC)?u&Qq{?baeqgy@'
    'sUtoJZ4|UUgKY@}&fXw;kAg(4jrU~8y9fySN=4Kt8Mxl#a5SzRr6!?U780U>xL?>u8xn(cu+efNFK;TRRvRLqxIeSI<5QsCpNtj(%JF*=0qB~DeSawILhJ_f'
    'l$nV!OYeG$DZoqE<)=lwHyq<u?-kU83>lZZUfP=2B!FLOn|G^uNyaDu(v@1jU}Bst2=4^$Vo(KV$}&M)f@KU$+))zas4a-NdtFR~=5ar-A+)vwTXAdXS9*7L'
    '*r1fQRr(v%W<$2fTRS17cj=gLW*rG7RQOLMb8hV`$!7lCeMf#*=cbBp`ylP63;4Uhzh`%UNmlq~hQEL(-2I4I92hVa-@5I4mlk{Oo+uAACdJ(SpEO%$IKrOQ'
    '`qu5jtER^hLb(fII=vf3C`j^X13Dc&JQ&}4?z-hcbhNKu8;u;TUqazb3<a;zJ}P>8PolkhyjoC@TU$s>A^`bswm=>224)V*nTUMHG%MD}Xe?L}9giZ0y_Fi5'
    '<sR}{f#IW=HFUDR=OtyP^ztAqP_wh+{k)ED@>$Z)XW6+Bck{Bn8F9i@3cPTY+Pf{+Lg<>UMxyPNF9`s8@jBbdZF#j}I~w*eM#HW@>|VFrhe2&S3DAnUqYK*7'
    'h1kjP5>PYKsF{`BAU|;4h}f@?)mlW;6ZFy)uwj%x^NChM)f2hY%Dp#OGufb+ut~>1En93p9Q`v(#+_Z@_?x@P*L8s+8>%MbT?3w7qvOsm*=q~jFE_Iun1NEd'
    'UrneNvVXZ<YZLnJl@k8q2_3B1yBQsTIe#K259k4pGqN4Mfo*yG0{?l*9NvAuI*cA2xQ~G}9{cbs{Ox@18fRa1)eQl(nne=<2Y~>(ueRXLN|foKC+lfZB~sKQ'
    'p#~SB;U`=-W?J=IOnXQ0dATC5VduA25I-5(`fbjhu1|$FS+c)q!v}^_MEi2+LpJK24##zm5T97oreVFKr=5}dYav0|#UK@25NqK^4d>08o)iv>T)TFp=@Pe6'
    'U!m38)E9}+z?D7;0HiVn#Faru#ujcuX1x4F0P#d2(M9a|?SWOs0N*wXv@g4DnONKL1Lv90efo}45o_$2&5F3UfS8Pslxh(O!-8~kY#8cmEe1ANK51LrnQ1uE'
    '=9oTy3IJ5HP6EJt5l5GUO_*2MAmS(WmxTflTzw^#dcO|k7!1EjImXLRpd1DN_7K+hlJawGGb~xNG;6b67!Bz~yEMq3QFmiB+{MDJp`96h<>63n4S($f5&ayY'
    't9<0luB9E;6}cU2z>X5t%RN7@M(qNuPFpb&FN6Twhp9)i1xTqV0Fol1y$V|;Wo#|e(xSkUl@z=pd^SQC#pC$#@bHn)Q`wJW9l1i^6v@|X4`AgO64|jd=!UaN'
    'Xg*}4G>FD<Ic>ukjb0k7$pPW+?&i*nRjs?3?)mj}fUTCC1L?P0a)$H97{3u*e+$|kP6KqiPh0*6&UX>o14r6aB}8h&vW`}%Rkg^9xT0{yfy3nxs_g6xx%dp&'
    '^)y;DhPEDJ+GD!F#DXZ?H~BFM{TKzFNpBGu`v+^)7NuH}W0-_T5y`A#kwqM@4%$_bx*O<k3adF`T=<4Ld@6&QHpDcw^C;n}#J>Gbm^Tu(0a|ys)0#a+!-KqQ'
    '^s|Zn%Po4JDoy9gLRXvgV=6F)ySy2ThpTIMXS^M6gvlT=o_4FdqjLZad#j&gTRe-2q6vn$CW>n~v0VPahFTj`Wq*~Qd&(5Kl_a5I=yJ2;JHvsFKey2rHgmU2'
    ';wjtmw>&D98=caLq$eF&(%nzMld@0bYVlm~`q2jAS4yV4{_v<HBtZKxth}Q3sf~=3Sa%mQ1UM3lq49RzBN5%r(EzXsW|SVYc6RI-Nuqun5(8yZR5SF)s4oF6'
    'y(h!b#wdq!5@Xg=iK%KSEtqB9wAYCZYb7id#$;FU*UkODbDw7@PIesFyEQX|(am%bBzONig{kgieIJn{brEcsH;cp4+-T3!j=fs5d^A^k;fyJcoW<RbY?!?J'
    'E6`nuWqN4RN)>>Yi)e<WGkW<Tx*EV~7hh3<rw|Yle7}m&^80ULe3m)c%HgaW>Iidw?*0{%ew339%X4@pc0itlVU}F&q!Sym5`v2n@DpK#n@q21cJ7Frf#Rvx'
    'clB&1*xnuK2Yn9BE+?oJ0a~;RYNFD8Y}EGMBwof9^x}S9D``YE;;uk#q6!66;z*dlONwuiChbz&v`Zys1WT?Vr;_HvtUO{?0QgU#i|;v)Qkhf<rz}ZOTp_7M'
    'PI32dm<iT5u&veuG&_;J1MrAcoq_XG8)_p}1&^VT6i%#ohO9WoL<X|G(vAiBgc2W0X|2F|PMUmz6x{(KG{cGDn*wPfq0(dn=QxCguXraQCNSv7DAOlOfyGOT'
    '7lOIMX>(Dl);Dlv8XbK%t0u5`NmyF7d-@<DWapS&f$_q@8CCZYjN*ZF5`+O@3sy%>0?UuBmJVe@fh2bpr-Q+uj1a+9R>0qYxg+=nXsmQFfKx0yY?8a5E}}&A'
    'jFtVc2BG-Q!CHUe00xAy;5(d{{GOpl42SrNJ_(s7L@W?ZOB%`^$W9d6ojk*WYe7{67a%9XR=T+Rv54`7a=esI4>s(`dH3oBKXhInfAj3kv#&*ua<NJeR>sNW'
    'WDx+i0DS@QHe9<YOeVnYDyEaT2t?BE3{j}ZVTgel%+4jix?GhG*s`OPu)I}phMBn_cFdFT1caknyfqv>SmQv|gb}UYQNUxJ?NejlacTKl0=Ee~sr%fxumBb2'
    '>~R7eEUfq&mckuT_`$8W)6jwBAYzT9mT`pQMZ>ipzl}t1T5I4&(;x}b8D;IdZ<!>xm=RNJNxKCF0$omFgFw(NxDtF=kL;ADjD=PjK2K}PfVRKgY`>0|f1`Qw'
    'K2ixGL<D(eDeN>&iyVnK-oX|Zk-hkptZCHr*BPi}sv0}HzHGW?lt%B3HQ8oJCf>%77^7@2$~FsuQXPm-^rd&p>(MJcS`su(76tJrI_sM2vSzW`_yO<ex5O4r'
    'ZPZ>ewN*7A;0Np)G4`+WtVf9_cQO&R*vaVx&w?VFi%@kq;<K6fTL!)#C}=r!mOwH17LM%C)k3S%duEbJ1V;x5wu@fjzMlf`eLr>k{3RYxgXcAomB284iA&$^'
    'La^=k<!<lv&+p6k@5j4dt;c!{_j0tp4v0d9Ij%f3{pEl}?A}n87Ig31VySE?11;2XyP=|m7*v+No5=5o^29XZ*av6>mTqoj3#{Q5r(9FQtc<sYFEl1iWP*z)'
    'woKdNshN?<nI#8%Qc_*?;p?7kaw@+Y*I;0>s(Xr22SymMnuhFei&8Zbee|v2`tMTmG)_%CjszlZ=s)lPPJKAY<1~;V+hO3}NU+SZ6&=VX&PEzMcDS)bg*}UC'
    'nOE1=`de#WQc+o~?}fI$pjZYUBb1re!GzFA`c~G3=3;IH4L+N&rV_Q(9RyaXM!A)u74k}5N263SBTG#nyV03WVw^-eW)7zz4D%6$suIgv6)6hx&fcCx#2yY)'
    'dh6!QYhcY<(4O;HKmUZuqu3W?eC~P_h(T`mJCISEGb{k;B3HouQ;tv(IQZn{B&NA`I`E!W5DSVUA-5Doc)MDX%#78s%NXQ%)`D0k9buU-)>X7<f|9gaOVmzK'
    '2^Iy8Nhv!LWsD1u%vYHCFY_Lp6y)?Xnenw@w%g2Ym4{du6Q@YE$=fD)qJXA4x>U2whKph?E#NRRGootjJX5KwBXLq{TEMm1*G)p{>tfm999B!n;L{WMuROh_'
    'Qje)if~4%?0vOxH5tVIaTJPV#|3?8QPlA+o)Kc#Lr!+~xA}%9*hQvrJV2-DZC_jwlhN!ETtlr@f6pI8FwqB6Vy;uQtfEolEJw8JdhDgstMORu&L{zh`ARi=1'
    '@@VwQ$^lgX!1R*>09k?>mt<5Q0klczF5^n}hGE1``KKHZ-!T#^on0A6X=KY_4L>W11Y2#)rxdCosDnkkM1`*vd9$pn01vGA7tYrz)p7qBB|7f^k<%Pyn#{AS'
    'S+ctO3C$neU5PeMs@x)s7*V+T2#CfcQc`Wpm{BEUv#g|QjdsQ;xwNHax@;tZ!i?Y(BhZ9CD%2M>%oJ{0ge{f?D{3ugP2H2)HV<%yLiyVoX{j<Su`M;VZU$6Y'
    'rZ}&TJX1#{nmRhu)G<>{8yTPywS*G8;;%{yrTk@Gc$D0p^jWL##V8zK)gqbsvnJwy0p=+_8{2zu&K<VLG&dspI2avt+D}@MMr`$Yblq3tn<&95GI@cWk~*|5'
    'vDfQw^ffq`Nhq>^p*NKXJZ@FQ#kAImlxjIazo>-QsYmlTg-HuS?TO{13=+4FB2OnKFuE|nU3tL;n#6H~L<7B#Xqk9isth0oq`GWFiA$zu3xRsZvaArBUGQoK'
    'BnvUjfFjee&@{>iJFOEwwR#@IB4a&gs%A%T<w)WUPlNlN=-G4*N^iKUbLwKq#iGyG&dO_UsI|4jT|Nex6ITJ7s7VB%p<5&XI?d);Y+B$0C)oB(JW|J!aUMCD'
    'I@vh4lgPVe@O8!jqJb)|n1|PQj{9cq#xZt<d)%@qWLOxl6ct5UtC_l5ywGLY+Y61K)G#zsMk|(c(X9fLLfu7_iABLc6f#G>rLEiT)GI+=Fc~JWt*1nkI+-Rx'
    'dj6@?(z8KL3_8k+BkjW|WDQ3OmVn6%p9L;3T8Ya~oiCnsom-3yje-Mg+9D(=(#}w(+9rLjAu^DO1z}NO9&CXn7N=yaD1$xxmGY+f1nO79u@ZUFMunBRqiT_b'
    'RC=vtm(Sy(#BxbRRG*4lZ%Mph)I6kXpBXz&vN(4n_l(UhYhQ}p*YcHOqqQ&ODhPLtJCYA-?QD+gj_3@sAJ)!I?Vmd#>qR8CJ*v>s8KdrW65cXeHo*cdZf9vc'
    '=v;}Xt5|!WFbk2rqIjE>>7PQ+r;_$57Eid(w8P3&WOS04xY$J~HL7M>O}TkWN-QW1CBb|5?>Gv2knVm0Na5+Xdk2s9;h!(X9F`F}XydZF`xo}MnMMYo>AaJ&'
    'c*J~P`+5TaAqYPNGj?CX<WPC%T%RS#m<b*tAq!PWP@Jt$QOGJp3O0NRI%W}l3{c9)!hu)<6P;l&*SmjZObY#fc<AIJ`TZ5>LjgOuK>P=+{yP;_`+fyWYI+I9'
    'Nrb1Bo}a8M&{UP$D$uB#1B4c2*3J<cN1TL!F)lfP&Gf<5NIjR0Pe;SUdL}+v`|tT8@2s^d2g>vR?@HFJQ6_%1qBV~XTPFShDfY{ev^1bI)0qR?0wqv*Ii>F$'
    '79Vv@v0Lx{n!?T;n5pr+H43N9SUO=c4I`T}i7>_XM@#beppagmyVry%m<MGgJRFibMfr+Q(k(k_g(H--V3GDl35;k@GQexEL9nBfs^ZYs)Coj_mpvH`IFp&{'
    'Szu$cC;WYqQJw~@D*kF}^vmF?*HJ0RE^pxVg*M<Hc#V8iPD-{jQc>*hQ*|)^ust`mnYG-lyxsGM=*<z+ZKW95voDpjBfJzVrJovuGnul3_;?HNo1@}aRv~=&'
    'ZPm-VN2YxNOIMO69mn?Id2=jkWez6yH@&boIBQV%d^c@jpKb>jW$sf~&7381u(Zv;5f4}95&=`XB8`d|9)5n{w!THdNcP@$4`fBdMisEukLgObuImQ6<vB6l'
    '1kM4_Wc2xo@k}VYj_RiqrljH-(Qdy=tGmB+oKwgr#KtH7gCRJIZD<B?B<;YdxPQ{*9n!+h0U-uA8#pJjDh>z580T^}*dofW-O=3=`(<H`3xL$Zz`D`44nJmH'
    'A9KcZ{u*4fIrYuaZt?E$39&kPq<Yq=OpeQ|%2x+2w6{(+cv(AeYhO!Kn#pmEf-QMlN?=!G^Mb~XnAu*{2avqxEYQLl;SHP>o=+&LVUc`k8#N@ayT1rMN(!ZP'
    '+L{F_R8V3hN!?Dwm4QO!R+>eM?gA0ul?=AUj!ZfKw5c+mq&lj&JVs%+zMVt(D|5>l7@xu?|NrKZpUNK{vC%tt8k&WQ%;1!5o8Hg{Ivgs08+N$fFd~-N)UJZh'
    'C#9$q)8QsM{v2c6)E$&UZ#Z%eo$4~qc^_p-R0zF7#A1?{BEZ5fS;}F0!nyHM*gsJ3H1)xdikhJpiGOn(U5urkOJ{mba~Jy8NJ_3dEE0nBUG9VahH4mWi7VF7'
    'ghK}N>@ni7&!M`YDbX%wJkJwgC_%$xgd_VcnEZ4dsnh5}-gSX_Z9xN#yvVbCg=}@LAwq<eC-feb-%>Svt}2YSXz0d_C?w9$0Vm<LrD@R{Wd1%ff4-x%7OrLw'
    'p^V-1WnT>Dd5v+~PhHVS_ClRB-9i>nd0S8-X4i1DCS&4Bw3dA>w@Q8Km@z(HGhrFhXMK#^7?F-KXX=b?pm|HOcwJ;b&JpUFWObJGLF%WZl2VX~p?EXo43KB5'
    'BsR2GU5Nb5$F~~6XK!m4W94Vtv09!EUwuU};wVPF6~NzMG(Gm+AoGUcj=7!IK$n!_nV-pH;F8Y_ELK;0vk-6U<t%mD=eAQo+i384V+J9x8Bpr~ovwDdxcd>!'
    '0cH18n92DXKz@KD!MH^bR|cx(BOkBoy4)KMzdU&8J(e|X;n`wu`0&wZkMNmcB1yw?27Fk4C0m$Z$)4&SfSw!@=~wmS{X!hwT;4i&|HHXi-14DeWFx}y(j#cF'
    '0fCCvGrZ)eDDhq$P14G=uVKUqG5)ZctHK|ZQBuI$t<+<8n@NcyNp43~Ii`yOjEQ2N%rXxuJbhvg=CKaA8vzoAi`kQ021R`X;<e<~4um#q3UfF1%c?{}w|}{Z'
    'n*+X;#Fs>Kyb!tmxS(vT=JT^vRZ)&)+m7nWq;5cmndAh|WB;Jl(nT@?$UsGqXNd@GRI)w?;gi7?M8-Lm3s|m_Dn|1IN*+Kx>R2z$B63M-V-=s+NW~`&F&6C_'
    '>Q**jpIp-$C~4@@9-(??N$EW~Xq&4Qc+tDk^1nDGFnv)Scoc0?J2nen2VW=^qiLhib=s+(Kw-9TXlbJ^FF#6@zWwnFde~x$V)4@$R3xp`i!6gc#!*UbLte&V'
    'wP;i~sV-|kd{-O4LEqAReA!sO>aua!M0gbdJUp~K<B`yH(@WQD$xmnFqa6yPY>?WBMkdBK=<sEIT(m9Y*fVoz9Wa2Ov_Jx**D&-v4O<2Ujj4>dymKr<35>&%'
    'EC^{c+0$rh;fyV$2RoloMWJ=ksru<GS(Q=&qWkKz0(7n_Lm3|aPm1$lj5c$@Lvb+5;gOc=L7gfYxipJqoc8#qw~JO?#zp_Yd&10T_i(c*jopLP%LE6H!ct0S'
    'jZ;AAc&L9kH^$)N$P>UjcRv;pTIH)aac&qA*`ilOvlSi;1nI3h{A_m^C!?3G{x2hsODk|+ffTxzMCf!-nk3e1&p=(HLhqzeukxG{GM%^2{$U@ZirMdo_k(a*'
    'c>3*d5T(3Hh;#9-xprqqCFs7qOo*-)!V4+TNFL3yvlJu-s{5H%`*`6URu6~@`#K>Es-$2|>E|Md1;vWXf(FjlF;GJ!llQnvOqPp60aIX8GPIZC$mxZwN&QP)'
    'UoyaJt-gp$r>>=OYWLDa^?PZKT5qI~_iVLZvZXKnz(R#a`IwFxhHFZd>YH0QM-YKCpp^-0M;MFg*CGY!grnKibJt}4nmXrn63YmCQhHWo=d0kXrQNEpQdNx5'
    'sb=n#HAYK<9AE1aZO)IAmxlrC6Zvs=KHRB`;PG`c<F@oFnNCEz3%k)7a7HrH;kdnUX3O{O>12G9j*+ExWFmBqRg)zK=cmK*I@}paTMCOhugiq`V7v=Blx4SE'
    'ce}pK>@6{Qv(sT$r-GVcUWz=KFQ4PCshGc@W<J{1i>L}$UX~-#yDJq`t0c95s-yTM>gqQJtgBG1cL+SpRn6j-ip4*-Ua^E~Y+aForOBBY=zb7_al?<U3O*Vh'
    'L0|-3lhvSO-j?-EdzlU4v_xdmRVzpV_yc1J|7IR^aiaa_dhI{)su}VjE9#4`Fs;YkG3!-|6OwN~kVooSl40)hHQ$zpH||~w{bGf7U?;9hxgQ3W_XKYX=F-vn'
    'o(g#~$5^C0P7)BTWdBD(qM*?e<mf?S^d~;N2w?75fK4*D<l2G%V0AVs$;Ktau_935l=-TNv7(PSfGsylPrwX(jv$~c6J1ccjePLdxTsiWZmm>whzWl4Rg#dh'
    '-YZ<=?v38>Mh^Ucn*ERlKZMy2A^aQtfS~^nEj?$j>;2B{Q~$#nQ<sp?vi+Q;Zk~r?98i%A2;FUbm2#0pY3NA`;&cH2#50l=zEK!7t5F=8<s}3)P?Sa(lQG_K'
    'ap(xI%z0|uT+)+v$Kj!8cp?IzMc5Cs1RWv4pl;4Ec(|l<XQze--#<0>ABN`Pe<G}%z-Sq(rDrOkj4`Z-gfVIuaZ9-C+D<Tvs^`QjBFmZMq7}>)bipSsuVisN'
    'EMu;^m!jolPI9L;PHWe)UX!>Nw_akZd!+hA7WuDvF+%h3z~#u<>_Oo3A<}w<LC%-f8xVBf3{v+HvuNEiUA_jge)8LAGvA`9<IIj6lmklt25-;_a{faSitFMX'
    'xItC6U(jWk%4=1VX%ss)E$wtn;N4av;<rlGwv7e#Fus6s0uoIUr|tJwsk0MLokrPIeEQgbG*a`#{O8panBAY>hr7Vx-Vflv-f!NQyCkN{B~P{RY@F<Nm`>?S'
    ';UDjcjK23zdsqEyQIxAsNeA;%q-{$U`)5!ZX{@V0Wmk_I_Xr{(rASD!m>LBVMc+5s-2>;Fr}7FitP_VBPR=x<E5Zl}V03%3ZmGByXdloMi5p}q(63Qn4Ae=}'
    'QWK6mLf^9{s%P=O{7sL2j6aY@8F-k9u93%+8xfhE#$z8A9C~Riny6y!4)&Q4!XmhA20h?RY7O&vR@E$ZMB6x)Tjw=O*4DUHcVO$UI$0G5$y=sJ{h1+Or+q12'
    'E9pDMVqMd$=*4}|%yVOxeDLF4d{n#D^x(1o;V~YRysJcPI{bP1VQg$F6|=4|F4`!nr4}D#5<P)ych>0>REElCbA|q?(Qfo%*SBUOc+m&GJ4;(nx-VNn7DXPQ'
    'RocaW8aKfTw_Q$jMGQP>E8JyNYS&!+i0dGjqEDTg%iSLG1^DmjfBe%w|HnW5_q{Pb8(?{aiudjh@Xy;#<q;Yo6}-_Vl>0D=Q%dPY3)u^<p~MwRR6>o+@U8BC'
    'B6)+oW?4CMZmO%((U%8f=@U6>7!YyM&3X%(jU8d#C9-wO*M}Z<fapKP&#?ad5uFC=XZ_>`bl%fEYScAPJMU%g64;LbY;~CcO!)3!P-3SDFHuTLB!3vCz3Q@('
    'P?vD^MT93Qs`jc1X1j}%*o8#~c3<wkfBzoY{qdXQub!Wv7z=%HW>&wYghtoI;3ISSta%BC-D)W^T>uQ{Mz6#z1|F9fCd?_|6chJTx(Zr-cmg^Ue=&9xR?Zu('
    '1FBxZ!Gf)=-T}(92%)-dFQ^k>3+{V}(mnzsZ(QyKicg@4$WyAQHtWl~zk>LX>EtCu$qn|2K2Z3g;p$UYGwYG<y|-H8ofn#fH^Bok1#ksK*$T_gbS+{kAiXjB'
    'zQrUDV+9%VI>>l!6crL{tI}=USw=SDW@%VZ4*3F6F1AfoTnDvFH$lcVIl1d$=(3Qp+AWtySXnHlA|vg$YO4!J)lI1ND@a8L^-KKdp?Q0DWnG`m0PAW=Hr(Ek'
    '1iP%-FVDvFG|#C_Xb(=pz5{5g7vZ0?b1mw;sF^LvRxy3(%M)(8sMxadY{S58US~{jS)xhJP)!Zmls;=L;4Ek9k|H3)tlbYY){Jl!FVSlo`s|k`11z$8x*s0S'
    'G2wx7DXy-t)GpO;vvjF^bI<4AJGYQ(S=%)Mh5T~F*o|srl~m@QZ(CWN1)9KIBl@@wLcMfoJ2ZCWYJGIf_Cf26Mzs#G4Ca-%e5w`0GGfz2vFxsaVfg}1&W8ux'
    'ho&0bo{p74f_3Z(p|a0rz{tY`r}vqYSM9MOCXgF&Eh9j?F>Qdh9@8IuLna<}VRdil9qDRFJ)!OPy{`5>Df9OmV!X95BnQ(j{Gjd_R~hYHtC1D?BEbJlE{hDX'
    'Abo2!9O&3nx__2zp&|Wj$TE0(h)gt;?s&agPX96*nesEr;nE3j3c=?}#Ba*KIBB-52pmdG>AY8Kh`9UQ6t^0NrZ{I@u5}ad4zX7H`7PIUQ<5AR3NSOA$7xPf'
    'h;lVJ%p$vWP$-NAy<%-301BLC5L0L?CQ(U1){T#DBWXKXvk`P|Woy}65jHDb-2lu;q<BqZwxTygTr43}EaQ|?M0M?2s@)oC+1P>^<%%%65-|%U-UzH}i%l^>'
    'Hz?w$6gm-E2h0nDSEV+Ri|%AIrqN26%mbqqTd+il1O(L!Y>|<-8C~C8YK-n)9H;^>EMV=?^{l$+S&0*eje~*T6i*@UPoz6rF@76w%;Zl+Z5F921t67HXs!Ab'
    '#ZLru9FSG3sLDx_&4PqXUVwe`XAxZbh7(PBX!FhPSvkA6I7EA4P&M?a_SuFYr}^54OBWV+eTI0gt5%Np3_YC2JnDUOSL=FegBB2BI~I?)pIu6vF<%&aN3k_r'
    'D}RHHNNCl)-}&#$AN~uROE6^Lt}=+|pT=Rohgjh(KvppfRCd<qrt)3zT}L<#Ak5cDBa}^BOo<Uk`m_f>*QoLohl9m*O@`pQEvsl_>en8iEp>}*=@U+*v_~J%'
    '!`_fB0jLeFX?3VuAp&b{@H9H~T5OYFW!0iSX*zNY?tuA`rL$a>mA<o?m_kc`$R*U}0(__>%&6c`bf*z{(v?K0Qpcc}(WU8O3|wch(|&te75OyD$G(9qmgdv&'
    'iLa-<(|!Zo1gF7W_`Zos*@wTb4>AIod#2Ug1bgIEcQPU?#apkvGlqvM8*l*>5l3Kv2Yu|)J4FO-^A$~Sb%!lsbzMZt_7HvL7~cb7;EGbO6r@6i<^W)9&9f!I'
    'Mlkl+z5?d~ojJ?k8jjf*mKLN<I7*QabTk({%#P$eCvb=Yp$O+MeoL1C%j2%VyQxt3AE<*Rml+^tHd(y@71l=OgHM%l?d3IQw6s{ED6#sx(f!`(pYM-%z574t'
    'daJO++^5Y5W%zP)Uo+AT(;gyKTk?eA&c)(*trtn6XN$UM)>y3zT<sNA=We~2s!`ii6;eeTB@J`i=I7K!pcxb`tw^HkEG}KGN;v!zRu1Zv$p0O8U75<CgS2PR'
    '+$UU-szl-WM0X&@mUt1frgEqXFLk*um=-~L7Bx)0*-BZQME99Pl^ZhuM$Q>}_PS7N#uf2IjdNr3M4KWnPL(HAlX>e?4U!qDld$zVXRXviBh}Zsra@1N;}6R<'
    '!Z`1|wqlj8sAw+&G)G24Y-F14lnoRMhXyQ#m-RB1B8{(JyAsE$=@P2?4m*XUPt6^P4JlOCvDCquE$BJ5K(woRHpYH7?u<BQeMS|aF)Lf7ss>_#2VqV{QbfU6'
    'wDpP$1NL>zf4ZGRR^2~x&?Up!fnoviE<cPgmg)^(;?b8?i{Nunby8dajL&MA)EI2s&p@SYbm%VWD)CI{@FfL&_MP^u%hy~@)<KsbhPIwX*)pn%>-}Ihi-2>X'
    '>Q!BHY0&}5T+XYLHz+sgNTDF9L}^u$Xk?u0cdvc-W>Ho7Xn(&1xRyaV$UytPS|)6zg`dUQzVKNtll{YkgNOSV+nN^{4V|7n<(J}i={H+-2ts!}i=K+mDee^n'
    '99E1MaW3zw-VVGxn4Je_(VA|apZuJ83UrH3HpcZ90c_1;!U;eel^tB#b_zWCM~}w7KXu<<J^J$X%WvKn@6-2J!{B|Y1Dx=)C;s8*9KQsg3=c=chxFC+Z=b$#'
    'M{R~x-2Ss_uu2gdJ@?7;=PYOpAC3+`AA1cb4h0nR`TMKzQLWF|x35ZM%Xz%}`D0%K*qU;IJ;&pF{^1v2jMiNWDf)XXJ5w`_0V@1B?l{!rCmMit18{h`&s`pM'
    '^~SBpc64wRe%XhA0&k>Ccdl!GFvRAM`oEz=4!=L32c9?Tya$_#G#ozJY6dAfF9+y1nNY%WkLCi1IRpkdjnCRcl+(wDC@ICe>2{;kXEnn~%y4S6L;UA6{O1e&'
    '=OO;{Tl@#{Gz;*bDgG1UKN0>j7Y4T{{%^Z3vmi*?Cbo-f{#!Y<eruD@pvf2Av)}d8oi1+!dA5A}ngY_JKF0YRXmRl0;{59vUA`E1kKrO8&Ai-1nPy}F8S#M$'
    'zOlH$0H07W)5ifS3>2BvaJOQ2oJQw94?*}Ybja7UcQkL*3DUFPN9ZpId+SH@JQdgVde?np@IP7jQzd|-Gz;Qu(Rs6s%6$_J>AnpiLifIVjWOUDrR4VUZ;*u+'
    '8CL#nC3xVTA~H+&M#BL&rsx*e^V*CX_+5LCw21YsoEN_CpZ#3`8eplB7#Bt$FVGE?e%`!&8f$lu?FbdZ5^1C7-s(?;F`11}A`N3G>rxCcJE&MiBG`^iYht$T'
    'lhhq^e4U-K$GNwHLMZT2Ue}>Rwl?Q0NeKhae$$@KhAQU_1R*NZ$6jB|T-6blM#b$wCS<pUatgaPt{KKCY!$C6z{2TgHG#VmHeJ__tH(RbyT6is9Cm8Fgu_2A'
    'P1`a$xUzz);0-#XM+BAn2t8KBnkI3MKg>v=<6RdYyWSCALEl1YSe+xS;Qb8myKa767PB`IMsgiha8i^gZnU(znitEK!r0JdE1}{Gt_4iVd-r_!*DRQe)QMT-'
    'NCs1JL%kZlnH4GDFu@gB<?3$#W=o3E$VC<H!*GGPz^r8fRmH-kNrUZc3Ea>}j>uL|ST*|N4Xn{}3czrVBR=241uhH_g}64yeJAu^k$Y9N1Y*|O{sF^!5r@yH'
    'ehY96D@RL7Dxfa}J`(p8o;`yU)&c+MF$9A|+#$0s;&u5cn~IrB;T!5%cS6Mw>C|xh{6&oofsk7IO@URMHw2SsjK?{Y_|zJijwQhv>23Ys>q2gEJ(^whXV(;<'
    '1v`lGHoJl~>f4X5>!*awF+HxRyl7R=Gwti-Q#hEed>G`Ql>-9?$fyLE!oR)8{(<~Wu;GKh8S$I+4HGWzeoD(|7VI-OsaX=7UW^&CG3*b}EThs}zYRKW&3WJ)'
    'CrNe*9PbK<w?HQv<zm3v4gZd-_Mma2FAa-)_ekV~dF;p%xuzS;jJKGUfV1Bq8c&Dg{od@F|2`OddqeNZ!Qf!{3C9&*Oi1Y58i$~5Ph+ZSssp_6SfDZsXH*!a'
    '_hk5Y-k{Z(Ar!sR9Z}!FH*xS%->M=0=)0I6gm>M6=C=R$ub+J*tqgr}rJ-?Cg>h+!DE<rpGPK&~iAB8Wg4j829{Ly!WMZXt`CHQMg^>Uzjxww7rWuN2>T({s'
    'pT2KZ%B}gXC__<*4t%MsOxz>|mRF=iTQa#wXOyM7#0wJ7C|wmaU@ALiD7Dt5=r^wX7)un(ZaBkX#J#zqJ9nh|b#rnp;=kgqF*PIk2kuNEfr|)a1vxV$`3r?N'
    '`M0#u(RJw?LUTEimjqh%{niS?Gzk5V12mU?Y}|+ygd1-4f=?#1Vn&xZ!TKx$=j6=^Teq~=AG+bIq~H&ugcpeLz{UX~6J*77>ku$;Pv8Xu(|ojQa)tq*k@Cd('
    'd}QX$jkq$HvODd_z9|K|JZ&+0=%P|MCX>blTT9KN#a#^yh*@^#WK-CcL3Q_Un3fbq&dIyU+eO%?n=g=%_#$Vl9~KnCkeOy?b+bbApmGsV$u?B*4r~{9!uOB~'
    '(3HQUT!e0m%R8~kn09+FjR9*x!^WEpi;gX+w4`u6kV1hsLK$7$I+r5=mAJ>{2wGTZa~bJoDCSd+G!@04LoA(7IVCSH5=0;Dfn_FcX{C~AW*ModaUrP=L=cG7'
    '`7lkCQh;OM88%d1nc453l0&*j^-YXR-LY#?^~4k{zGI=n`UYCRe*I?h=J@6BZQlo+TUhi=zC67e>;5$a%`_DJ4DYZImrv90E%YiCX)@6Pt`ot#lL>4UEQ$kb'
    '2{>^cP&EjAwp8q06^0s_H(+Z(y;f(EiY<njp0ljqCo&<oQcFI8(V^UntlGotCqvF82kBJPh}*!B9`l!C#fps9h_Pu<1WIE~KLaruh<3!J9J-O1$!*4@TJ-NH'
    '!!2$LRKv>5tVwbq_GpSb)7V?G2qea0iCuO%!X44vqOXV&*hYPU@zrN5yzv3}-#aYj^HosN9b?QU(Y-(dA(xXPp|I4RHB6FdY*noAQ*7F;qHIuKxXtUkmXFJh'
    '4J!s{-LvD)&7X3z7FC77-f121*SoJ?bna>YRKGn<$GVFRo4U5Ay)9Oo-B||Zif!C|HzeVZ$XHbK;w`>;YdhQR?er7(HBj|0*}p9)F!roHUzO3&!}{KxTh*}('
    '5ax~RYpu8g`_h2iEPDr7i6wo{7VXyuFmGGv1Tr9SE0YyHc*yhczd#?Ln{2#owS}Qc?(WhC=PgN9hE;)45El7zduTCo++CfTbvk<Z#dt$eR%uVmO0UkP)^Mmc'
    'P_e}yREVe};FVH<KI}J@iOoR>xAPeEtJ2SncdEiMCNXR<v0x@dUe*LI_^#aWU6z<bnrwcnVH>5wlIVhL5ScCfQEyq(#FI5;M0>Q>TwcdY=G{<o5+Q0BOzMZN'
    'I+8H=*UZs+N#$*IFhHVM68ok(AMFMJ+ITN5Ik`cm)&y)*=|x*6@?-xI-=4}J+f$R8o7NU9DkdWupN@tP4{(DJ+CYJfK_f8NcmxC7)>FqsHcu@p?pq$}bh!8B'
    '*rf#!S3P$_*R<>icm<YC%MS3vcOqR8rSr6bb!EF5p}j&*?|^a{*Ir%<_>^c`dxxonO_%`Omr=TaZ7!22El`ZA58A?7+P9Cbziw>W;N5muu))Wtu(PLTsO}M+'
    '`1%=#0$Vz=efP$QWeQ0pR`@ES2!mg3)t+PX8Xv5O90QEk!MzSbv@)~~w`dHvxCVv{6nt(D#)bxeA;*)RG`pBQJ{t*}gdB~3>H#T)*oi}mg%?7PjT|W?*pUc$'
    '%D`86$~3r(`reY-zmgG8H`p!SX=Yr@ww8K?l50SSd3n6b-X8vq_%s3Rga{g%zAO!scqp%0tM2}SDF;6fGJ<B$fN>khsOeU)#lS9R@g~rCp=*!{VyLa9Xj+SO'
    '<kerF>8pry!hM+Ve=Faq8>bL>**owx{$#@q=N#bW$DAc9;=Q<Bp{P=5!`qh@KTr7W)pc}!$5qC{XvOkhm*ul23s5n<>Y6OC`Qln1xH4Q#KM`hW;|Ud5B?~M&'
    '+hQ)-&pBCp7oQD22h27ee$n>up)CO;^cpHDK9D)BZ`$VCrXc2SKV9F2F%jQ)+MpXX9Shx;1njg#Ppehiu23b@fZdZ?fHiS*CLuJ-$afJ%OJc&OUoy9*%Dqro'
    'xZ1pZ1C(iv6h$fe?aKHTHQ2YP#ojICv{Yqx)|O>=Hr}$+ovzVdt)1M{2d(AW#jCDR=iX(1;h{R$8y+5he$aP@Up)H!z}r6B*)CR|L|oB&`-0^suw=ph3;Ip~'
    'L8Z$HjCHso0JLI@^uewa3KBcjeiSTi#?T6<1h3q-pUQ<E+a536^cZzpus;LUUFHOM872LJqW8HwqQY_nE8dSyf4HMl7)82q#u^HKUBA0h0^IqTY=ELaPsAPZ'
    'e``HSnU_qMs12mDQe5e2kr=*~f7QNMT*l}?obWibv{mXu(P$@6-ddMcHsdpG64FI_=q#kv6h7!qv4J}#{KBkN#Ix*Kwh}KJ_kPNcxZs6yN6OFa$7AxesnZel'
    'D)j?j*+&DswjW><6|61)f`^j-x+D2l{c=*_6Fpv0<Z~Q2uU`G>4==E!i}r2i<SNQROL~3$=H&VDi{_O#=KU{`bA~yT6r7vT6~I_{a2m<WNX1zt?qE`0(q#~*'
    '(&ZH7eo&m{K~YA7<Km1q;A{L<^f=OqX6R2QusbIc;Q-9BxWgn6&3hO}cIEc5@U{OMH%fb}y}b`5CQAo&Ec&3pW<@mNh_J3N<bLY|UBxrB{0VpNFOw(6>Lx<b'
    'T`MbGL`m+uucHD$uyIM&ti0Mo$5~c<zlzL@S<Nd``ChENh%SNzZ^r7LDbeR15#yeH0Jman9mIc>cgr>|5(fI%?mptQ?V4`BRG{?+TD+q^nyv7POd?5fe<~Il'
    'Jd1&W23Yd&!>W|Cx(K>4AsNsf?(5Q^t3FTf@87<9>D=7M0*X?5xIdD~GOzD`#6X5yl-a`7N3`hV9Md_Eq?5GnKZSAN6E1Mm2^F7-O=!L;f{TEC73`=b@RIn9'
    'YU^aqA}ANm+i#Ee4!?MaK_gFJo%~6rlJH%k6toba-GO}<*|fl&2j`R7t;(j7AQo`C0i3jT5z<n))Gg~Bq0q;DH%PJobP8-ZP%NHaQ#8{AjZC1^%`z?mxT@xl'
    'goUr=lNO^PidFQgaTx?@TqW)wjGXCFt3JjQkl2EOdbJi87~MoKFCGu+1iWAuH3F-y>#jRdfeItTUf6U0fCLN_uQLKe#3|mey;|}zp-(~(PDu(}T+pV)x(*jv'
    'Y25>c^^$xJFd>W})9cG16M7<L0xK?~?5~M5q0hSC*M~oKF~wyL>|jzZ0w5?5UXZ?k=MVUS28~yh1H(OUu!ye07@#pL{isg)NSa^{KJuHf?+yotg9EqG68H8*'
    '<Q<KD6rz^OSf-**F;|U`vZw^sxD+Sd{-54HC8xf9(=w+Ib^DO?<=#u{@G~nS@LNjyQnmMqS$!8xZT|+LhqrPgw83~cpxxF;EN`c?H+qv&T?b%t0K|v8AH|+M'
    'a>~_|k8hFwg#YAN?V*appr#g>P+Wq58u8AgEgY_vIVgv;82u<MF?B2`XK~CSOZ}L5nt$l+y6@rGuy*s_BPmliub+7JmjC<v=$ij{_HIBz0RNJ~JzoW(i0?5j'
    'tiT{2=+a<01*#|Rvo~*EAwKj{j{u^pS)cYxd0h_5Dg;@$e$}3HxMQvd&b!|Cr{O}(+S0THjIVz0px+nHgv4_>V3p|{Wcsm)Lw)n?^_y3JJbwDhXbJ@PAOG~v'
    'a4yTu=GA)^cJC7AEc>+O^079GnT=|~H?(?v{LM2=UDR#bWaP13Hz8*KFSi%k!nl4*4qb6#Dnf%*o?|S2AD&V$+PH7(B33xyK|8vJJ3H`vLKce21T?G31f|W%'
    'L>NhM-C<YY4M`}2dOQCYP)h>@6aWAK2mk;8AzT&^z|fQl0031R000*N004Gna%pCHUuR)-WnX1>X=G(?V`VOId97JXj~mAkzVlbKrNaziE|ti!5m4Y^AyKd#'
    'Tf5km<phhxpm(N8wstr@?(U(NHvC^K=nyDCPC_oZ@{i@K?jFvA<Vp~-7jgPgRb7v-9(wr2qsr(<H?nvniZv@YcBzW51`i%QxDace%ZxLzmf7}SMJhS_?(*y<'
    'OI2YtXNo;Ld-`{#1<yy!h!w5RCD+VsKQMe|BF(wx+kbBVBg}X(I4!kW)8{+Ij9e6QE>q4f&wiM_d^KY~SAucF)<U~=e~SrYb!98frFmp!sTO+smbT3xRX0Lg'
    '+?XrPSCB&7iL|mj!;(=qT0lOof3D<OF<E4|lc_O#Nz8d=MPZ4#(sChIg96g>!h$sxGM)*xl*Vp9XgZTA5YM^$R7|jfNaPaSIa_cGA(z#P7Ya{=(gt!>Ds91f'
    'QF3iW{k`O7iA(k88>5QBT&oo;xup#jHqP-`A2J)`&)7{Vi$#6pth7=UJRkT?US-lInM&{K18!w7xcu?_{Osb@>{)VtarXSh_p?hjWpPxfLPR4L$--D^D^KfW'
    '{nhv{2Uov7xcW^r96UXHJ-bN$Hv5OCn=VCqD>6F15@ZL<6U%RMk<3+9xOFW|sS3l_B2P+uzzWf5z&d{stOG0X<^YR~fG(lxWG+RX8CrsCR>JHK4F`ikCg!lT'
    'DMe~yQpdz8a|G*=R+=yPgceDv;A)9hxiAxUqg0MZJm<L)U4g_M(GwXsskzL>WT*ZsxaKu3y@Wo86L$&rf9*qtd}aY3(&RB0v(q1+y?AvRBIXI3^L)wKT%=1l'
    'B|^vh)KXOtiFwC{%a6&OoD5nkZNTd4+I`DHTFLXofXKA=tTDbGfBlVn`4};oB{v&5XFME^m*OsipBozw-F-3*E|L$9bHy_gdlmU>R@~WG6sgMKbJM7@^OL_u'
    'Lw{4wS)nYGh8%(ysfdZzh#|ae&;k8XxC-`~Of)0e<LIJ^AO|6^TPh95+cm3JOx?T@Rz*7|M0LCnHjcQqa?Vqm_~%7K_QkZVfQG5p(wLW}D6%-Z{Py$&7kc6A'
    '6rC#VJrRM<1B!85@toX<NCjI%M~xt1Ejp%%un#1(dI(@~`(bg6HCe{Pqr#pGjdS4UW0(9NzsR#|h9U>cS}w=BVEY07F$V7W0b;jr5r(W3xvH50v`d~U#IBmK'
    'h<#b}+da7-40ykjg+c%Tn(YLHjrIcPV{iA_0_Mu(TmZiDtMpsqPA+6E6I2=ZX?MMo7n``}q0WT2!(beelvb~9uWQTnK!}nGyCogN1HEzxbi&UB8Z^KFM8(lp'
    'y~rrV%w5{i^p;x3U9%nzDDQFVHiE<iO~=_h<$!#qZrw3~EOf|ih=Y4Ck-R=i>vZRO9u8Cm!qYin;uDwYy!&vM#<N|t8UrBigo<A}`a-`wLJl?d_{+Y>F0ZMF'
    'N3pn2dIg026;(znsws|xdXee{5uoG4wi3uI`ho=Ds-v~N<zHe11&iH8!F2|EP9n)kyp*5#mJBpq2?gl$xM%RWVhyjZ(DJGg;~IGVi_r0qO{Xk!T%u1GqcJeC'
    '-@aeD1Dzr(m>%Y>?U&1yv|am>FC>0Fa>{GA+$yI8dEEZ~X0U&)`@n_*1aI!>xp#fth1hi+!cGrs(u1e<F>}CaytJXzJOsWBF(8Ze_AMp#=0S&Qh#j+3ca+sS'
    '6E*&`ua#8qrO^YT&ze%aMYtFA9rsCf0KXcnUujg@JA7-3xceD5c;*XuXe;F<uM_IZg97*YqzTQwM0=0+N<zW7R9PKmwP{m*RqtHyr_cjJ{;+*-Rp#)Z)knN@'
    '3r^ZbPmat(_7sx)9_5|tV22AyS3yyOBjK(A{6v8UgK91!iqeJ3nX#jWl7>p)P!iU@a<oKf=gW^IbBk_5*rX{-_7X8P7JfFD^row<Mn31~u2LM;*QQ+_{i?kC'
    '=ja6QmpjLxsGlAPjV@{iCkVpyQ__xu%3M;RtUG?AWDy&{lE~uU0Ee_0T{pP5qZJa*^}WJ(|HwjZfNcTm@58;apzm-OqJfMoRFYKOtI8KE?iqXUzZX90Kh(Ua'
    'NTGu8y8F=NII4ImtvpAN;1@p+7LL{-C3lkmA0`IQVCMW+hU`-Ea{C@kLKSyN?oWcuw#5#>ri-UzFF*VS_gb;(zIQUX$5m=D6&u%wv=xb^$-REJ=Q>UKBJtjZ'
    'AWYS5hw`B1J&EXd$UkJK=peP`E5sk~VwbZ)3EyKXt#U**Xw8MBN+S~%$U*tNM-9N;PJp{sfREW}WkSv&k+vVuOoEb2L{_GX{0D@U?2`=C5XerT?R#JnCz1rN'
    'XpCt%!}AvDUFX{*jk{Eomd)Hhz!w@3VeQ^5&<;wP{7|R2{WqGONA1wGn^K^WNQdJjDWJq8!D7_zG13tKe2!A>vzu*7!#e_>*t<F$S)l><{R7LO6S6DsrnM){'
    ')JwYpJw%HZP-4M;+mR=bowz9Xj2d*`>#rw`w5?OVDs0Z&)1U9%!g124|7dU59rc9mC7r0B;BctF)H>~PKk+O?hQqliLZ3100Y<0$Kv80ZOV=%G9)5g|3s6lY'
    '51@AEt^NYFtmsj~4WDpZUGjk&&NiKN=ySy0-Gjo`RJ>t9=}I<<G2Y9JZPJe1)%9@jdFk=`fE2%QUC3hb|Ci&4B!OQ?mYpW{d_A-*kgdZidfllNJ4os~1R&P-'
    '4=Mx~nj5y8JeRJWucxo$a?=}TM&DAIC_12CbOz8XrkYW+Vr~xIn?$$Ul0JPm%{JAI8_r7Kqi3PH-2OLHBR>!I?^;Xa6CzFCT*nipx+#q_DM7QJltxX8dYJtr'
    'ZlWD8Ur+rWMyxB2YAobBUQ#s~M&096y{IS~ozs_&QTn8)*<D$fkcyHd0BSkrS(fl{JdQ|xsPqVur!=KKaxCD<#}A&IgkU{!!Fu9Li4o;%5+*W~l@c_)HDVs1'
    'P{YkhjX)!my-KFSO!rIm!{zc)<mEJa?uNaF{y(DZkGlHfNKNy|P$<=+=>-+SkkBcaWHceQbSiw1K&ofc-3Xixj(v^qetPZQQ`m=7`zYsk_J(eQR)UVtF5RSe'
    ')SCK^*elp6{B*-+>Xn`eDvI6ea4(yeT9Wo>7Z+y}C>(nu=DHKJG3WrHpw<i~q`Aj~=BDG4RjZOl+N2NAC`^U-aFa?o^#gtv;)R_)9(MBOpFAkhwSdD8nf?sF'
    '$HuNoAlyk3ih?AGyyzqytY%{$8^gi>08mQ<1QY-O00;m803lq6MM}Xh3jhG|AOHXh0001Tb#7m0VRU6KaCxO!-HzMF6~5O~Op*(ViNxJanxJr@0*k~(6C~ci'
    '`7K<7m?cNjbSVxqLu$PaeAOpOdr`DNuKEc3V*SpUAw^2$+G!W|uEaTW=KOx=%;9_QoHfp#UF-5pm3vX$)mu}3G<)~mcdzVEjdHb>Vk2uMuC9Lk>PzwU<+D#e'
    'zx+}-b8VGqcH*<EPk$6^UCKgaW+!T^i>(xe$?(7_a40h^i)1!?djAh2WK$cfUrFqLrOPcIh(cd0EARhF%er*6uA597@Jqy}GM7TVR9WMfHy{+H*&8P$gwyyi'
    'Q#(i@MI~J=MXrRC_rGEn4i+WtsSF;fml}+%kY%l`Hg>1*At5DadRG}+gWsl-)~VUrLW>*<*LtT!SZ%*A1pR(xO4aV$O1Fgu?bp9LQ+gJatZAX;@HM`+L{%Z{'
    'HH2utyKPhJqWjidSJq_8x$enb_mPgD&HnWG*<-O{p7S(a>q4bzoLJ>du~+jrfhJIJcKO|BpMMKFCO;FAY;s+vxyfE8)m=3E{_(TVpZvMEzK3nrcPV*0RePPo'
    'b&4rxvs|qqrks;j@uQi*k5zSJ%hmu1RzLjs6DEKpGEcAXYUSo}oNU$0TyGFb^Ehy7>TEvb(i%7^&F#FkaRRzH(aw;uWX;cArLtAD(?y}3%1oKNsO5_A)z*~c'
    '+c_yYJmF{lLO+p@@#s<Kh{QihVE~8Fo5za-F>y*cejIkN@w8)`pOTT@^14tbgb2LcKSGqk4)~Kg{Yr^Hit`>5c95~D%*g%Pb7C)!p2_~w>WJREb#w!wB3Bk0'
    ';4rJqdaW~+%DvP@koww~V(!B+x!vk)JCAy#Q7nuV!)4bl_0PFAHcxNWb&3e6RSw2aWZ_hgqBJ#~7kx?Gub73%wW~~d|La~AK6Rbmlu$5}gbS7O7_ir_0kpu>'
    '1#l#ne-J<5G^87#;RkgM2&hO)f&xArxsRMLO%n0xuS2ldrsN=52-DP6gS60gA&_`vv{e*<sAeEq?mtRCi59>&SbX)ZZGZ!?)Xh%Xo3xS$?bTC+>jFn*s-is<'
    '2|xmV9KukqdnYA6pxPwhFqH^s@dT$o=C#Mx8at0JPmnEFdwf=wfDqbyOA#8o%wow3O5OW^6YM%zSbQLW;q$}Uam;7-gxTHT_uPYq3;MBuskvFP=i-n_8JT+3'
    '&n1^_)lQNtH~Er~W65|;Mp#}X=TXn+j4LiP6?;C!x(2{Qz6Lo8ufk`#G8=pU3%flOo1o<Vzl4N?_G7goI!Z;HKw2{l^p=8uDfRuQ-Wq!sjze9s9JBo3gy7i6'
    'AUuB5+tb4&B0NT@9wnS?kt-=M50s3MeLj2g4Hlli80@i4#+GByCbJ^3QjZIq(tTq1sjPK2AXR%=G?H?(k1L#FZ>Ae033M-@eYXRZeoLi(xTVlL4FtpvR;F9v'
    '#cv7UYq_fs2M9D&c1Mo3YNM$Q$x-$zRTvS<qw!rvn*#K!FdJ$y6zK_iK(5#tSN9~~gSZtzon`U$DY`6t#{-Mq|D9MFQ9>91Wue~?d<XVuhB#P33j9IPTY0Su'
    'ol9hLX@;N`b^BigkfPrl5y&>Ki#r3OniB3S0UNx|HIL$AUZDshXWxH6S2e)g^<jl`_IVpXFA`Z1KF)uR$ify*C{#H=riy_Y7elQ^e<D7a(#cB@$$C71r#YxX'
    'Rt|B0P;f_~F(1)-$rg#v&MwmP^K<(D76)`jd5u1yH5>X>?Y8qVJE3;?BzytWvlbmq4@A$R4(1Z-`Jy<vwHo+Vquk8tNs>3a$_2{;PfOQW6kC^R?J;$M$Uuu#'
    'uRe@Fi2hPWM3b3Zmz!18)a&K%qqrv>_b{H>tgR=o%~79m(8mV`08gz8z1i038aAL@6rnUl+_=leQ7e3URBNIBSx21+H3RhcxZ(IMLOfB{O2R|wsKgzL0&LT@'
    '1KPbozS`a$4#h%^8wb2c4J*SeuX&UfSKn}D6*v%2euJ!3Pp~6?Sd=!75U6@BGqic!7pK<>ji%zD3IYzvL+9tInT(`oiw_xhP2Ulz_d-zB>jK>yvTceB$ty(>'
    '=J%|E1fDqCQAvM}OGe^jnhM8)%cnnn(JQ4QS}xlnx;QPOl+eqiRdiR07DtW8nb$Jp3$x;nFWMO60(<ZX1Z&X>r06rUn<bMh>1tAQXGjScbwN68%7k_tpVWj6'
    'xl&6AuFt`?-Lm8@LFOT!_{G4g{uUL=H8$YpxL<**C!*R!9_cP|33ZxSM*AqMnlQjyB=lK?7yQw0A2FA!fzvjrU)DpAA^u@;3OWW7`!Ed=O@WIYYQ<a*-}|og'
    'ZcNctQsG}sdh(F@og<F8vKw?M=I0A>(c#8hFg(R)%E~4rQgqqD1-Ae`eD8mu3xsK?d}AA~c=!Looj-aL!X3-JT8WF(^N(9Dmg5?Y$PFy}R?><tdLbhYMYin#'
    'M&R*Nqi8_k9u{@r)Zn9vF0L-bqmNIY>4XeZX7=p%59EKqlmP%dnA5{PXo<T3uImu%6f>rhem~6m(2j?^x28~T7~38WJrEox<-W_x0Gjz}X72yD)byj0$=qzu'
    'dqaLg{XQiQz#prte&7#ko4+XDLJe*)3L|qjKVosHPod&{kJepr(HmogM)0P)prfIqAy}%2nmYM!!kyEI*3da+Z@7+q@y*rK==FGi)OXAqS|oY<|MW*=fiRAB'
    'ouQ`ij%&;@)Qu@}gm^suq?9{pI;PqIxyGe{VWHbQTDfVumJ*Y4t?iB#3Yp#QTZpF2wzAwn@b2MiSmXPFHiWoy9!>QW==zhl#J);8YTql;ka+O@zDsPO;7Jf6'
    'o#D9j^a{P#>ek~OQT|4}eL$}Zsxk+)-s#i|5*^)>A4cx)d$AA1#kI~fi+;@klH(tD)Vl^rC~`;)C>Qe3(nhl}MEBFEoz!KU^s>T{?KnEQv>T3uujv~=n5I0M'
    'jkii^l$)k;*p<jUPh}vV`zZ)O?5<KP8Wc~EEtfvlmx%SZB0nHG1eZ-wj}Oa6FJ{@+Xdv(EIm}-Yi_@*Y8-4om=u<SmlVX;JZi{6uZSIQ)6@`rLhL}Pto+7Z+'
    'gq&MdRIBJaXFP=ZTmB>Oa2f&t5m7Ou;1>%Unl)yc=MOtsHvHa$ZuT^re0u-4tMG=y&lG4ZP^j8Olal*V*X77EjG2OOkPi>Z{6*v1#&|D<xwd-a`yYBE0&^HK'
    'Vwx~P(U6R$ZoMJfw3H`(a~C;_Aj(&4AwPWWRgd<ta*an;RQJDZkfm<=q+H8QX`GsHU^wj(5JPuJPfX(<c2ULy7q{SM5N;~q7wbLY)yz8`?Z#2!Rf#Ww^!?Br'
    '(zm3Q<bYC@)#ad;^(TCOkMEiuEN>?_%JcrMo7o%+(&2E3s{D|+pTty`dww?p_f8%k_bfS7t2AjF4<4YoByfk$>*I4z!q+H@PaBrLSSO(t5@s^W;}gxtrF%fI'
    'aY@F{>%=*Qi;>BKRStNEAfd*w^X}r<L*c>L<@oS3tzXzayn{|~dB6;Vp~pN-Jr=!YFg_W9_-KwEKYModDB`yn3&F2L=x*RU*^^NHa5kC;Kab3&z4=B;`qUI}'
    'a=_ej8egC0chrS-oRW>A8`Wr!ws?>xjCJD4QRiV!nEKWtyqP$PnbUdVG(&QpJCeO^SK`-ig*B6@e+Y*6#FfX%!&`KE>4Z+y;Q~w3_^y`G>nDyhKO6UDvITsZ'
    '9EZ$BzY#hoStcWcI=P7sliRop^iSBIrls7eG-dKMrEV%sBd?3U*Xnxid#rf&Ur<W{0u%!j000080000XTtXs9YNbU00I%r)01W^D00000000000Du7i0001C'
    'b!2IDUu17%crI{xP)h*<6ay3h000O8001Fe77)PDlnDR;RT}^R7XSbN0000000000fC11&004Gna%pCHUuR)-WnX1>X=G(?V`VOIc~DCM0u%!j000080000X'
    'T!=+V!7mE{0P!FI01E&B00000000000Du9RPXGXNb#7m0VRU6KaCuNm1qJ{B000930|2=I008k?00000'
)


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def unpack_verified():
    try:
        raw = base64.b85decode(''.join(PAYLOAD_B85).encode('ascii'))
    except (ValueError, UnicodeError) as exc:
        raise ValueError('Payload portátil ilegível') from exc
    if sha_bytes(raw) != ZIP_SHA256:
        raise ValueError('SHA-256 do payload portátil divergente; abortar execução')
    try:
        with zipfile.ZipFile(io.BytesIO(raw), 'r') as z:
            found = z.namelist()
            if len(found) != len(CORE_SHA256) or set(found) != set(CORE_SHA256):
                raise ValueError('Inventário do payload divergente')
            parts = {name: z.read(name) for name in CORE_SHA256}
    except (zipfile.BadZipFile, RuntimeError, KeyError) as exc:
        raise ValueError('Arquivo compactado inválido') from exc
    for name, data in parts.items():
        if sha_bytes(data) != CORE_SHA256[name]:
            raise ValueError('SHA-256 de script divergente: ' + name)
    return parts


def verify_sources(parts):
    folder = Path(__file__).resolve().parent
    for name, raw in parts.items():
        original = folder / name
        if not original.is_file() or original.read_bytes() != raw:
            raise ValueError('Fonte original indisponível ou diferente do payload: ' + name)
    return True


def bootstrap_run(docx, output_dir, profile, check_cover, exception_reason=None,
                  bookmark_pages=None):
    if output_dir.exists():
        raise FileExistsError('Pasta de evidências já existe; não sobrescrever: ' + str(output_dir))
    if not docx.is_file():
        raise FileNotFoundError('DOCX não disponível: ' + str(docx))
    # A verificação do payload acontece ANTES de executar qualquer script recuperado.
    parts = unpack_verified()
    before = sha_bytes(docx.read_bytes())
    with tempfile.TemporaryDirectory(prefix='gd-core-verificado-') as temp:
        folder = Path(temp)
        for name, raw in parts.items():
            p = folder / name
            with p.open('xb') as f:
                f.write(raw)
            p.chmod(0o600)
            if sha_bytes(p.read_bytes()) != CORE_SHA256[name]:
                raise ValueError('Erro de gravação do script recuperado: ' + name)
        argv = [sys.executable, str(folder / 'run_gate.py'), str(docx),
                '--output-dir', str(output_dir), '--profile', profile]
        if not check_cover:
            argv += ['--no-standard-cover', '--cover-exception-reason', exception_reason]
        if bookmark_pages:
            argv += ['--bookmark-pages', str(bookmark_pages)]
        proc = subprocess.run(argv, capture_output=True, text=True)
    after = sha_bytes(docx.read_bytes())
    if output_dir.is_dir() and (output_dir / 'execution.json').is_file():
        # Registro adicional de proveniência local; não é log autenticado do host.
        record = {
            'schema': 'gd-portable-bootstrap-1.0',
            'bootstrap': 'portable_gate.py',
            'python': sys.version.split()[0],
            'scripts_sha256': CORE_SHA256,
            'payload_zip_sha256': ZIP_SHA256,
            'artifact_sha256_before': before,
            'artifact_sha256_after': after,
            'artifact_unchanged': before == after,
            'runner_returncode': proc.returncode,
            'scope': 'gate estrutural parcial, não liberação institucional',
            'host_attestation': False,
            'limitations': [
                'A conferência SHA-256 não autentica a origem remota do recurso',
                'O registro é local e não demonstra anterioridade à resposta do host',
                'Gates semântico, visual, workflow e aprovação institucional não são executados aqui'
            ],
        }
        (output_dir / 'bootstrap.json').write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # Não permitir que o código 0 encubra uma mutação posterior do DOCX.
    if before != after:
        print('ERRO: DOCX alterado durante execução do bootstrap', file=sys.stderr)
        return 1
    if proc.stdout:
        print(proc.stdout, end='')
    if proc.stderr:
        print(proc.stderr, file=sys.stderr, end='')
    return proc.returncode


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('docx', nargs='?', type=Path)
    ap.add_argument('--output-dir', type=Path)
    ap.add_argument('--profile', default='institutional-v3.6',
                    choices=['none', 'institutional-v3.4', 'institutional-v3.5', 'institutional-v3.6'])
    ap.add_argument('--no-standard-cover', action='store_true')
    ap.add_argument('--cover-exception-reason')
    ap.add_argument('--bookmark-pages', type=Path)
    ap.add_argument('--verify-payload', action='store_true',
                    help='Conferir conteúdo incorporado, sem executar auditoria')
    ap.add_argument('--compare-source', action='store_true',
                    help='Também comparar com os scripts externos da distribuição (teste de empacotamento)')
    args = ap.parse_args(argv)
    if args.compare_source and not args.verify_payload:
        ap.error('--compare-source exige --verify-payload')
    if args.verify_payload:
        parts = unpack_verified()
        if args.compare_source:
            verify_sources(parts)
        print(json.dumps({'payload_verified': True, 'script_sha256': CORE_SHA256,
                          'sources_matched': args.compare_source}, ensure_ascii=False, indent=2))
        return 0
    if not args.docx or not args.output_dir:
        ap.error('DOCX e --output-dir são obrigatórios para executar')
    if args.no_standard_cover and not (args.cover_exception_reason or '').strip():
        ap.error('--no-standard-cover exige --cover-exception-reason')
    if not args.no_standard_cover and args.cover_exception_reason:
        ap.error('--cover-exception-reason exige --no-standard-cover')
    return bootstrap_run(args.docx, args.output_dir, args.profile,
                         not args.no_standard_cover, args.cover_exception_reason,
                         args.bookmark_pages)

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print('ERRO:', exc, file=sys.stderr)
        sys.exit(2)
