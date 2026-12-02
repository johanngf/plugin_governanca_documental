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
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

CORE_SHA256 = {'audit_docx.py': 'a48aab0dffa92380d49f881ac31478d5410b4872be5a077c0d4785e9e2113db0', 'verify_gate_evidence.py': '51f979a5ff97cc1ea16e07ab33ccec66e612f75b9643ee420c66c6640c4bc356', 'run_gate.py': '29ddbd3bb885183e8b239df192dddc0c2b9460b65acaa7cf74e3aece0c1d277f'}
ZIP_SHA256 = '0835cc6cb959676a017434879394912576f445cf316b6771cb460019be81908a'
PAYLOAD_B85 = (
    'P)h>@6aWAK2mk;8AzUCv{9t}f008X-0RRmE003ciWNCC?WN%}5E^v9xecO`TMwZ}veFY@%28b>c>tb8BNkJXulI+&BENLW7yLU?*21tNKNFV?MU|m$Mi1~+|'
    'h<#npK1}pP_^EeZ`nCRKzGTlOuegvUw|jOwX5=D}$UJ%S<jHf-Pwwrnt8#yqWczV;?i5$`GS5EUxqtuu@j6QCyi7tTitD&sCE4xIRh`U3Cw5*QzdCt({0!bW'
    'k6)bpasS1OKYsUYxU=*8_J8M2wVpw{dYw3DVI4bFyt@6D3_i?#C&{WJzWrBhb)Hn~F!i1DFioP6pCwrxpOs<i{PFc;e+Pe+MH$!PEeux2t0IL?D<_Lr@T;Of'
    'b0=KQk{Fsh^E|88t0c-xXYhSqM*H}W^L;$?h78;)kCFvW0zN8#SSRPyFML~uQ8>hT?<A`tFKc*xR)l30%ir@nP2+i;zzFiuGOU(qGLt{wRe83vDD#z5gf+f!'
    '#EX~kQ#LA9heci`mxb}Fs>}7fR==*)I3JQ?k)-Ow%T+pz>oSgqPtte=u)l%7ov?DAyxH0L-U%G{dRf=SXn((&FXL5M4f7(-;HyPmuEH9AmS_7HfS97p=W$gf'
    '+1V=HKRP&gu)hkE?8e<WzGEj*8D6x%-uc8ic{6=8OJ9~>hgIwho}7Gly!YuB5B8tFe&HN__4&bpH*(J7(plsgt{|*sl+UaE=P%wIzn;E%a`OD?$?@yqDjM#*'
    '`TE(*SJT%|{{A1HJU@8?U=7@QmcFj9(%AJK{JVHrioae!muXnwuUQf$e;^8T{T&DXr@nfXUwj>A(d*=c?0_Dh<Z0va_xRs;bL0DyI89#{;T&cx+C0r7@z>XY'
    '&bX}bSGAN6pM_WXx^DFFT`1vwmgn!qpD)XkWtg4Ct|w;v>iGHZVYb&<xQa)xF{1bquvPM3zJrh9Zy?<DDlTD13~WSsH?RmV0HhTV9PF6n9Jetp%gdLgkJ|*7'
    'Q9i&|yz}>99WKXChFj(KPuAvyJvrQY*#?cl>H^6v2(`}pI4+*Ymo@$IEXiQSi|{P|x{Sm3U&ruy>?}(78UVR~t$T3-R8i)s10BJmYFz*ms4D#M`Fb@2EIY;5'
    '5xiJNP94rF)#7+v=fArumT^`&?}63i@7E5J`S)d5I5`l<BF!&euCsaV)HwmdKSKBp*EN3p#Q6KUgGA(n(Ytk3ze>)QHLSK%Wnu9q|F%rvPbLLi5=3YXGX#1Q'
    '1mdicvdl~P1oo!}QIM$fZth_F$4SX7g?=5U$ytW`nSRak%QrYGL%*(5fcM#X>O{%;Qy4H?Fmg*o5p)9oDHIhAt0GP6fk$NUGA!cM*?Yvh4Y+q5uEK1Y<F+f{'
    'QC|7b126IyP87liQJH7S2eI&<4j(v!Iw^8s%?mgVa3XPe4*U|B>Z=#eo=jiA`ESpjyhfUEpCflj-4X25V>mlt`#FaP9uWEO;xGcd9MY>3psQJ#;LFd4pL@JP'
    'jQ`2jN6pqpMpvIUUmieLH#<8!QM_={d>*EQIz016)Hxg@>k`l$o()Szj(daOc&B@Z6Y&jVeVQ)@SsumqXRbSZmnYdEPKVgY0g88BB7DFs&^&%IOyIa0e820~'
    'uICMbmnX%*6Fmc^M^hxlDI6(vHTWRA&vPISz}pS|#17>)`Y^=5(xifA94Y)H3u-Wov#7dA>gB*40!wy12Y461scIa7-{FY+uJO4V^Ay`oVB{xnhInEjxY^m@'
    '!w?}I;7iZj5d(5Jz!=s@n=~FwxJDqUFWr3^Ccy6h5T@(+2~z){{V8m)3Qua+Gx1CP2wa`T^|V6Lp02`TfNy+gh6kUR$n0tgyDu;g<RN?*uG2b7=Jfz^rhv!q'
    'ouqP}=UHq3O8pJo7@;JdjRRKGRYIpBJ|W2Yu?2Vgm6(b#9b-8wiKgKK_(YhdNFnsCxh@q=s2alD)%&NB(J{;f+Sm(8csPZ}lVMoE*&GcjPmh~KK8P@QU^o@b'
    'HI4?<9;tLy0cWsiDvh%NH1?cF&S8UEnwW~#uzTjf-o+v%k=xq71cdt(Ssw{oD2}0&1!7^EJJ$f)z48X007`)0JJ)jf8xRUU#8p3zC4LbXIJ?t>No%&&G$lJ='
    'SOpgyaKAo(R>g4^AbALs;BQ<E{10{wOQNU=*9j3S-@#9@6S&J!lM=9B?iIVFHnd{&42}d^b)*bjc9dk)Q1~*bsC%1sf#U@DR(+<=2Ag1zHR%qBLjeC0BnBrt'
    'aE;CZ4Ddk&A2hz<A!ZifGm!G47nufr)*5+cb<)C9_xji$@lrWI((>O}1VL!#mBvGET7$$I6Yr=DP75&8BkGkYj2iO4hX$Q(U>xQKhl3E9j?KT}gz-Vpxk92i'
    '9k{FTU0!|zFd<RX51a@*Pcq{<{&2mC9tRH;=r@DIhNi)X%keHAXg<NDmm0-8q*ywHXi1KDU3!Qsyx_jf^@vm8(uy)A3!q*$5Cl&36efnJ1~q0h)>j4a-g%Ru'
    'Q**H-@nV5|`aGV3!co|}51%wQp4@O3OHg`flOY9}n+;paXC0dl-w(qG7-AA>JauhB0=cmbOSKIpDcD<)MlSURq$zCOO3e>c8{9k_c9T9H@OfkVF8J&I#cl5o'
    'Q0C_Er?6@$&K1imwH&lH8b>W{3>dn#sqAxRfbU@~YY$h$5D6t49yJcKKCWq=I2U1=iL)4#0eRejydTr1S-4O1adIP%=P|04bmo-GSg`rX#{Z%8o@8siA4;4M'
    '(#s~&b!q=r<~n`Y_DS`jaj1WgJciDb4=wiGMNcjK(DGEEx=z;_?7TcZk0U}6;bx=+ep2hW0i3&=@q%<@4;;=>zd>q9^RON?fc2bx=g4Xg(}UF-@Mn8S9FLsg'
    'K|{Xilrd<%)uhasTyt-uvm2ncF-Q~zsG2B36g5BFJSp7FytE&M+HS0}I%VNB`~|cYR`Vp8lGq;z=p<t470>~YhW%oBoK=a@F>TGL`};TeuD28M*6wMF=T{)l'
    'E5w=@068E3Y3Ui_Tw~rNPP03F#iw4!al}9fl+X`?S;6M1&I!`a^UUZ&jZZ&^b6}Z^JdFmPbB|e@@o0<mt0|K@v^H713I!p=&b1y7L|v0m@nd+T2&G2?ksC-8'
    '2hKwO{FqsM;{5#@z6OQ=5>z8JwyncT+TPF<1nO{zKYXU<Bs&LQ3LNwY-0z_4-~NQ3&JwhcnjKd$a@(3{Medn9<34CXE$D}l-L(#KJZmAa-}bhQ5;PnGzfc(4'
    'vJQRx0#B;OD&QkMr(c_eI0K?2dKhQOE)Za^8&I^hz7{5=FGdbxg*482oTk;-nWrHrw0Im+izts-Qix*I7ae#cm^uRDAhR9roIH8<Y>H<%8+6ie7Tflmuh0f_'
    'j!M4u_{$DMj=PM*C@$Nd&+_QX{<{6`9OPCu@#O0=iA(2sd?CjHJv0eHfLZl5Xmu7Ah=RtLQawa;2>}C9Xdc>PFA3B8I!h3&D6B(z9Ht47FPU(FB<ppW&vR&*'
    'k*Q!LkmuuE#8ZJz`KD#~B17Ujvb$kqo83?|kb~5_c1JM4JWQ8)jU$E7Qmh3UoavEj(R`Q2a@o}L4mis~cTLNwJH~hR(=_H47tdPVoke{Zvfgc<_F2?D0rh4('
    '98o-jWqc2fhywXjP{b6)DcWP;BxNZY^9^#-4_jm5D0v;vk)({l%*RC;v%3X2fYC&Z9}1JR4N)4O!QKvyp>LFW75v)D)tFxgU3wKVM}DDH8{*ZPy`lm^3yI?l'
    'NJ6Gl!jLO{S17S$7H#S|Zqv94;y@scwR7r!j(r>3c9@Zc8d%-Heg4hwAG<z5U>rj<-h7x;#P$blTczJ=wq6Z9uPNmUZC~($kyN_GZ_=49ZLfh8rSFXq<-xD1'
    '<`G}Jqpo-V{{53YBg;N&FU~X6@%O5EnG`jjPHUv5F`tMI?#VQU(~CT;fW0|vwBZhQb%M?o=@VhY(<NFBlRCX}R$=)bghJk!0LeuK`pNqk-3s$Kf)g($Ukwu$'
    't$W2%$3JB6v-|>W_^^%lGjavN5xdWjTuM+;>x#=d0j^xe=#g~9S&ZThfPS`)D?qqIVutAYWmtxUqCJF;d@Aa!<P8YobChIZdBs8$dU$AZ<vJ66pzC<UNr5O2'
    '*!JFGP@llsmqF7y)sjhsnY#)qZT^FP9*f8O?k?Le!~^x4iKr?!kPrzpLARnWhMg7x8Keg9X=lCn&ozILnm&$mF3A^dL#`JDZXxmO5;dp>qGOlr1_SpHwtHP7'
    'Uw46Rd7iHgT@r-)mx4f4^VbXyTPjJTDQrn{5c%l2H@MGbpzUw;>W-#2v2`z7TmEvxhYSwT_CQN0(rj1-r$|jUx3@U{sL8;#nzbdA)W82t2*5NH0sBla&x0|4'
    ')$mamrma9Dw(>jeU)Jbv%C$xU8wt|99+XAt;~xe#7J*@OQ`VX;i(aP&xll#|lfO1*Uk3}Zaya;|+tjB~8|t?Wz7I?t`))e*9d&5a>8Uj6_nt-{{_os^zJ>5}'
    '++G@Xg>|9I4ASr_E-N<Tg0Ku-n2r>A!V|JHha0zOPb>xFxn&%Y&JY*?_Asut+qNIk0q!sIbruC31kq}bYm1H5x>5&Lv$pk%o(8>ET+{Djt+yP*KGS>sM2Oxz'
    '8vqW~hixy8Eg&7b-Z0HC;u2V&*tP@r0A4JRQjwW07Ggw{dIRN+B;f<)VA!&AJaYpD26-~5Cv0H)F6)^TN#I3$6P-@H)6u7fCj-QI;7G0`gfi)4pPwE~JVWSG'
    '5erN*IJD(5t;HEOn2&<edNBu1J+W-6Af#O~#my?}?vil=Ur{^@3ej#{fq0$6A29C<bZz*nN<f;Xm<RX)G!8mPb^FtKoH|9E=8inD@hyglfEEcuKMIc6Gy~wE'
    'AF~Zy04@3_)evBL9qRE6gJb9oNpdl8NyFU@3NHr74PfE4VIercUnC<<>9nhY1L|Q7{B)|0VAgZ1;99fY!e{Rz%L^Q}<MK)r%6~1x8w%IEvCRK0sI`t^J+Dt3'
    ';EM1Tlq!}MPgpS#BHk(#LKQ%dpc0yvI@oUv8v^9U5Tv%Ma*~?tVg-;(91R<O1>g~)Z?~z|bRwaH<DmW@^w<L|capFT;d?qXNv5}?j(euy(=n7_pHh+z^oiaa'
    'L^kQ@1lbU5uuI#0rOBQLne3iQ*-`Hm5Xym|04?OcQNM~h&^Dk`oS*(AisxxqLL;;l1@asq7<}8gQI}UEVO_!=(UWX_?Cl>JfXri%+y`#}Z4@}->lhNx?8Q3a'
    '$e10RHh`crf*C(kXewDETho1MJhynpK#kGjw(8Bjz(5h%)5Gj)u%Jc@gOwTWng&h;Xo1iW?A{jBp-W_FIKMbzg3SrG|7#?oDMX|!=x^m&3>?cTDER9dJGmK?'
    'u@{skfSiIjxOKdUDLxRRXUj4<OE3rtrk9+>D*&Qf6A=uC;*%`)K<5Lu5tx%rfjRP@{Pq)vqu(60M=A_+gW1HQ_YrS=sXJmMafpG$!psSzqzs&r6@23SK8_1m'
    '5(<<=ffK{&5K1Rs7$c1lH@M6c4}3-ZrpnjlJXUOesF+;Qc@P#`jzP=kDUZEESQEPW%QlYOAei%{L<9#<-pD{;wE$yOtntO`^-R7K&3$q3j0uWH8~Dl>=hhfs'
    'OR2r^#=Iu-f#^&-g6qVu?eI_jz&|vjJwV$JT1Vj6Sw>}Wn#;qJpUcU^e16A9JX1Kpp7ai;p%|ftHc|WhxzUq6+9)7NXq37aV!(dgV8}-2o^hr<&b2uKH&#R&'
    'lWgf|Fd!2F1%uCE#o>p~P&#RzzxSOLZcru!5TN6FK5R@z@b$7_E=IUz0EJM^C$8Fe#P%l!d?yA-OkYk&u4&#?Nb!cL1b$wL4GS*?r`9m7vpF<`!I|-s2Sizb'
    '1Sc#DwR(6GSertFY|PH<=pGs4*6y_`clROK-lQb}z-^%ogh);xkv3&Fz5VAMTVHSL2}cZFRC4!QM$l-=g9o!bPX{ePl=%2dxdKQ%!pyDVZH;1>Eu|?dK(xZv'
    'qwQb<s(sVh)l`U-0qMPC=d8@vK$v~OmsMPwo8)Qcz)_OLd(eKp%1k>T+4s>9n4B$B40J|&<PU2&6P!du4$^)hW<NIi6hWH%nDlYB&exTYBiY(l84|HGVBrtW'
    'JP<p0H)?CBr^#D67&_<!mQ_-SMK8aYRyszdIR>Y{lmLvOJ0@Z>g=4)0yZ}IWxOvc;fQdBvJavSx1@{>GwSkL}ZW4lAaTXSq<XtBZ1M9F?Zc=46B|os-uhbDA'
    'gf<Ggp24;R0%va!y+=W!(Z+jp$h!y#`cg&IC>glf<Kbx1I7&@Iw=5(?0f}GQM;j7@b+FNLA}?<%r&b#xpv0fs-SH{V>`z9E0ObS&i2!s>BtdW}>_Y4Y^OTv1'
    'F-z|TiYdTL*yX2XvUfPatv)EJ2N^OhcfGVVu}J{G(l+l-^OB5F0HiCme#yi*UlQI4+~u$i&y;0?wgk%<n7E@P#!*)gasRrQ2rUx7Xdtw)13PhR=vR7o_Sm45'
    'wp9gN)n-GsC^|bKr1$BVaAu8#5-R*Bk~w$wmFDwc;l3fit8-l^H$F(a*%JOP@$dQVpVBqHnd2|u3AaCC76%4QB{y#O-lfG}xF^a3jY%=L|0l~=IgYSrwZ3ut'
    '@T%!?gi!7Rn9kr@5ekw#+JH_+4-O_bp1Wyz5FOp?*F_`a%}XepiILzn+DAoC?@6@xkJktaavKYYNdzGO&6lX7UBk>lITMlZm}bTL7>xxhqT^A-us2fUvfM*n'
    'Cop^zvxZLA_oAZAltB?jC2Dqdyr0+8O)*dXVxGSj;%-rOHzQ8C&VU!LGkdocS_s{+)kw6x3?u<SFJ5muxh*fZY)8XB#%S0L4*S=w2w+g#P6D)I?&y-XbSZW+'
    'yad$DHEQNnKggdruSD!u#A+>~=@EKqO4u;UpZQ2Dq3VfTYUSP=ZkTLXPT8aroK_t+ACCT+r<2|;aQy9E6q~w0kquRo$*uv<uF-Mtm+Z9#?pK&u56nO*-LE0k'
    '3)#QATWb^g{*@B`;wc@h*t;1WfH{96ClBZWk2A6zy@G9d{0#qj&K%x-yFQA)Ja8WZX*>+zSM<eV;TmUOec2BIw3^3L0SAEqy05n2%`24YpeO5TS*KFeBcTQt'
    'q2(vsG-g)&9j3i8d|s`|YuNj(6~s@5Howc+)Ay;+CM)(AZTY}(ifCUBeaJ?=)5A&ABg7{bwP{)J=xJ}H{zgbpb}>i=7sOh)QOkL=p(lldve2#_X}ZL%<SVp#'
    '+xj9A8o1I&0f1DdfVed1$k@Vd$c&dC2_T**B)W(le|KP&F(9zb0^Q4QTP8Mk{E72K=sv!qRKx~5X0syhEg&W%B&A-4!muFS99xF^MvH+hmQUIicV-%nv^mDd'
    'PXT~h)=2<(&y)CKxDE3P8$|r1{<2U2f@`3pQt#KH9E0JvDaUyE5tO6gzdMA@y`=mccNvzfS(>%kE{vA+qFox~&uF?aTJB=u*3ixjUwJr`TO-&wK}0`C=qevM'
    'vukOGbwzH+2C(B)^>QyL>QT1<tJ7AD#0w$7`Y`o)z62>11wc|Hv{&IyNf~#RX=zbl$tnt75k4ECi{f$o@bKtMp{KGR$2xL_zA2KgHy*&sF(k5MY0xcalhAy~'
    'Mrja@;c~hQXEb_gttJPAySv*vGgh_fX1W(N(*f?Z<QzzUw<TvduZ{6r!Sy$w?cp>)xBIx||HSz|Mtk5$o2rCJZCKXPDz&bcd70D{t~hkK973I+ogo*W1G}EZ'
    '8^+MqLri<jmY7%&NBbr}CZQjrz;o#>B4ht>quQcWOL7d8@F*ggRV=cI<JCdCDpGd~{mo!Cr;LlhFo(}%P}7!}rfwc3T$R{&&<pcc!Ztwb4|m$Ir)YSPca46w'
    '(SLP^-e*eFxwO#LCH<HRjNvYC$Kv7Y+T9s%CtG1MNQ|f5>F($qK*QeY=eR4L#YE8rLtGQZHJn%>|6oI{4XU!g%FjJzioBB~p<(EAv*SC%fsQ}#qAzUcZWqK;'
    '?#kbaxKeI(N+*(@bYw}lKLbz7Ka#5@3&HD0TZCUJneGOM<DQTJ?ZdG0in^yZGE!pQUCa>RNGyiN+jYkxx|^c`U=z$KJ!a$V*fEmEei9J_Wm8l;^v9?#0WG~p'
    'hoh}g4%IZltfvZ7)iPQz%erZ=6C2hlSSpOkuHmoi`@VCZXDCi~9N4=tGlS91bRMR+|CYg2_p!c@$dNh^x6GTxVQFr(=V`}YZCE~<tG#f>6i3eT_9r$>-u?yX'
    'uEH`sG-;&@z{_Pk$I=;tVi;cz;j~LGslZbN2nl~!$7uQebCjIrPQG?HD~CG5oS)l&#iSqQWW(|to{1fhCt;WsS3Bv&hOC6(Vg&qD7~!U~E1I1<B4?m@>iMpo'
    '?G)R)BmKbV(Cli8S`nZ{yP&2j-N#0)@21Hrsi7D5n?^|^su6byY7<o`pb|&I1YS{mi!^Ch+NND8F(X`Y4LOxG7v<HMSpncbgD!sHJW6F!C7iM(L2-qo5;^7V'
    'pD`26H?XbN12j94yaVuvRGp#oTpMa*RRxcskrYm>c#f<%!9)hKz0!^a`GgW5Drv32dQO^r!VKL35j4Yz;F}U@BBjz~L+3bxg|B%hASN*A$0*Y$N`WOSiWh>p'
    '!fA8fsMa@hWf~oQH?OC#cxhBwwR?P!5c2n!U4ik!;Tcu;5scy!=Om0mz!t2Ingo^~Tdy3-h5||MEXjt$VHG2S>%4@&0dr&c2578uFo07mJZzHNpU>k|^o*7L'
    'um+*{&cRxL(GUiNvEVzLnEalhM+`^!iav>$CPXX{O-mZeK9QX$v^zzP1=qs549`JMgspUb`%{_V3*~sJoB?duk@M!o34Z9jJpT5{t0&)x9_3<H9;}R0B<V5)'
    'YytX0;BB~eGnh<>-PKGdNg0Zy-8rIAkHZiHGnl`Z0PAv9I$+C=Qo{09;TdM;g4nT0qZ1I08u8X}^k9txRTD<EdP4z^O}0;s1IMN1>j>N?@TBf@?ZN`on6t+T'
    'bg;1EZ&(U<MBxWF-cCygl7omfjyuK?iWd#nef+i(y=kq18_mKr%;uD}>%L}^;9^EhtrhJS6bN)Vg)IU>zu-#nVLh@_nlctzY56>@DFfR6cC-B^S^bUX$@@qp'
    'gb)!FxuvkvG%a!@;&=mFTtxQbSF)y2+h1p(lBsIq>;|&whEZC*x7Oq?Lo)HUhQt_Udr|JP5Gd7w_(WfNH@qH$%A+Mg(_~o^kD{}#y)GLTtBW7-j($yS(bPum'
    'B~x2f^8tRqt`TGZD$jbHdU7WdQH!0NP4O%!<An%Sha*0pi@#;y`+<U%LuUyTgKy!;!9p#xD!peWnZ$5(fMB~El<wOZ@ZPsG*XJ+sfEqq+h^z#L=}TM%b{B$e'
    'zpZu$r~ml2di!>=>ot08#&EAjo9lomRG8z+Lo-+nNyHu;%F=@FeOoM*EoGpEI&QaAv=D>J(sxt&9Z{Z`CLH?!ZOGEiwQPYk+>(rIN|=@LHt>bkq=`&$@x+$t'
    'T0Au~GC8y4U{6Y_ivfH+kWEhIcasJTOjb=#G3vkw16I?J{oSEdjYJ=PYq<XVlst`76OSW-h->-}Jb+Ul4)P=mWyp3E2G<fSvus5VvWc^i29F(XEm2|5B3>2s'
    'm9_rXnpad*7VCSVtuHKB;fEMyrcE#*G?KoRb)mhOTS0@*rmU&N9d!qRRjN^Lq-ce_QrFR_l+4Id6Uc6Krjr;ak&c<eSp>s;0HLbF@>XSrg1oc0ClRrS!&Kg;'
    'IrAD=vlg`HJk-xWV)7{VB^aN(83kgHoBbYSH0BHo0J_K}aQ}=WR0Iw_dO3+{Zk!IhrxnD4;z-CHMG;=FS0poIb?hnuIi9s3)=5WL=8JU|Et;Stt=1B?6I6ml'
    'fn!q2#-faI36l95Gyi4YgOh=rekL=%w#@b}b6Xb?7RJOWQf>0C37#mRsg5qyEVJRFSW62yjLeLw8avNa>gq_Gl$sWDt@cfmQ2M%9HaLgX5;FMo1pX^eZ>iK{'
    '>XINSySM<xc5y^ySDDuP_wWBfz{!&!r5&}D+y5m^60nG?7@r|Ak_uShDI>}cW4R&f>N%@-cmyRPfrYIXq;oIVKpmh4fkuzd(1an<^H9;1))EobtSiWeDUv)I'
    'ee!BZ6#y{(qy#`#pvI*+)kgqr61vN|lD%OVu~Ysj2PANe#7bvZ#!(vCGFZdUN+Q8lTk|P}Y6$9JnXFLZ>qOo>uWG;pEB>YPjY@Uge?p0l`+wjxN0}z`<Z_;_'
    'Z+}Mf2X|MYjgu<32qQ)utv>*wF^QB^+bUsH3E3>Ks9K|)F-k6NX_>BCiJ&ke_{0b_p^r-SMFTUX+ZADpCBe!@%XwS(q_*t?oS{(uwpLoI3`^`vO>LS1RhB8v'
    't0&LYQHiFG&NOw*RMS=ls6;KH#IE?Ol0qqeSr;B9w<mqp>3cB>$JdQWX8x>=_`d@46rYXlJvir%x?`GK5q%tt4m#~etw<}j`h9%mEAdT~U=^9Xz)ndW+LYMq'
    '`CEMr4rUUH>|f|jB?3=66>%}GO(LaQPS7uE;dL6&JWgTKf=~xy`6z?LZKBB2i3yA@3~*OoaDgUq+#u0F?;~0!9+xTuhykfC+o8lI)3b#@J!4r`h|Ml|H3O1`'
    '7-mS3=~!qQ<%6Bh37=X$PhgR;o-<XmqqlM-@rI|t{Z934dIzO9+|_&P;*g6)zu!13uf3r*)(&_17-UXdhisxI5rBs7kO1g3TjYspfe)SVu4m#{9ZSY}<mBpP'
    '<J?Xn?~cJY83Tw0>ZE2K-rPCvtBo7S*cI+^$EJ{BVZ2gQ6ltSo>T2;qmu2rRG=9>+&`24rSk6Va3QP)h7f~h_1p`sY9QBs2ZttdE3G#x;FoE59N<^vCSsG^V'
    'KXzJrHmHd~M|nBcK8#Y<aHL=fn7r^=-~ywSxcb=n;#t?b#mLYoIKZ|oLXslw3}vcq)8_^v1DRM576s<P7Fc0%O2&#Z*u!5LZ<>#wekB|$kr!=LSeZMnmw7~`'
    '*E)9jA}K2@msG~hskqIS#0y64L%Q*qvEw9*b4PN|*zB_LrPzHPUnw@)_(HCNaM!pa`JmCx=D6;N&LI0?<J{E#xf8Np#A4f{3N4*6>P{!&Eu&=<EYRY1md1n5'
    'm1MR~v<C{a5ZNn=w@I1)DfE0QX`f>8g!@c8tV~5lCy9xRU4&AjYNj=mo5!TYg3?eCytn_3qo4=r_Gf?;p8js{;LCmZ=PNOXRg4bWq^fWKg}rU2kwIuWZ=@_9'
    'GvC*~-Vi_tqj%w)-Ip*qRNgt)X9Y55iib$VLRA`;XKPdx@*0tX4WEOKS;ikil=87~AeO*HXBf=&_Foy3LjONJate|B{sQ!&kR4ng{sUJ3or<dcu!bcyy@cW<'
    '!qZC6Pu3M^t4duJXw=OCLJKl$=Ln4>Nh81*mmI)m`rvA%p3BCkqr;<SCO%sG?*$_7tg|Wy%Jcv4O4e*pCVsV|H4l$ECjJRh>{lacX+USDvjDaQN}%v^O5Zsw'
    'KI)ocx8D9GgPl1vQ{#DSlunhibi!mB#WrOUVT$dKmgFBmAw5TTuL)DQ2&-CnI3#t7@)eP!TXxb4M<{8*BJGV57}1_&fY)7vU`HoaB~hTM6Nm&adomhuCNtNw'
    'z{X}z`1>TMJPlY?{MFXzSK;NLr&5qz-oW#PHV_<mt$b8YO13jnQSA4rI#_VjotxUuTJBfg?gfYF%@Nb>q!`(AAeFQ+UW%2`PmRI3OxZzvyoUGfQSmFQ5I+32'
    '>Sf&{)4qVEFG-V*V|(zTJr=bx2b24oUf3I)HK==mn{}{Hw+D=>2&k)e&XPD-y5`@ChpP&SfEitpMnw#dK09zb-=bh7d-vS~S<$dn1+4R9x{|H$x`BRqPK-B&'
    'a{x3MeSTs*6Uwfm=IMkfsdz?o+pn_v_D?<M6!HnN@rnOn2##VKngNWZ9XJ#BPnx_#TDUnN#NcK_=R{V;;h-4fT+WAgi1O=pba%vlSy<x&AdN7veza}Ek6G8p'
    'oH3oh2G?v)eS5T9vU~W5Se-mlJ?m5^$K_=mr~?<;TPGX5Y#g|aucax?<hVw`mZB>qu&=RsL1RzM?4b4mB(FUSw6Ml_180rr6H01WBwyM_4aw{FPePB9LMffL'
    'W`PP7lo(4=w-a$?pb)v0=CPu?Py~3T!@FWfrksD=RGCjw9aUT&qp+KA=MetN+_C}2$MDJjzj@@x@<&H(^d6puW}z}SIAzzSH?)BshsxiE9d0&^h$S|)tMIdF'
    'B`U@AxQUKG!x%Sp2c^&(#?FybUnB+ZqdbjEp;w4lO!88MSlA`cI80ACH=Yao2kM=sJ{VC^GxQ?yZ;qo&u+($q%&uteLjM{`$#sWCLXf_zebC=f4TCLl$r_q)'
    '$Y7p5MjZMastcMD?PA9BA_ayLwme2Sa?pXvkJpiUjV|O}7ns);G|<S)BHvfYR@WLLL|A!3?@{?JRm111!f1<zZp?^6;`|(N5?xuE7QI2{A0YGRJ4zejYW5Jy'
    '*iB#hVldBZjoW?dibk>*>ZI)!vVbbOf)X*ihMTn+6HlVE>}z$W)R&$a<KqnzmLYxC$H<Kl=@@gS&e#^3??@Ie%N)o#Mm>|P&XPVz{ghNv2{JJhZ-$%!@@$pF'
    'hSsVJQJe+%RwMZAb>m{J;_Pm$mZ!s4Ur~%Wiczlx@YfhkkA1huyd}6}Zl^WS1*LcvXYv@h;4=e@)ivHM#hYe1OP%(4*D0WFH2kbJg9z9RDE0qNSG%0w{)Fa$'
    's(&iX<N^&KKfsY-+%imR1J&|TfLC>0>>VC{b@0G@C~Mlnv*q65gD*e*5}z3+k}Rs`z=!2mvW5AT?5XJi7|0=!epOH2Ux}mZiyP<me>&I88$L9QY(zL-1_TW@'
    'AW+eIhL;?b72d0(Nm`lqHH<hR#vfL5RrsSaN(y+pm3r*nWm4iulG{;Lj_IQSW1^TRvns+GPoIQ?d8`BOT7ZP%V)i6gVcFb(crCfL1EI}^!rZO>vaZn39bD|;'
    '=74V{@ul$sFGOxWE-4$U{rqfQ*OVjKwWInnsaw!tCON_LFgWP6bdihzGEf;7c`5=Mm8{P}_+)Sek#T|L0#@s^PSE^-k_S+aI@T+*h+JCPSj8tcQt?Skj77VK'
    'x|I#sC)e}_N;-6Dk5Ij{wDKMubj{TYyck?+`Cpt8n7*hEJc>4H9GhjJgD;ed(Y8_OI_*?XpfuaJw6sy5mmej{!2b9dJ?t<=vG{2WDw0;3MV3Jz<0z%BAup1s'
    'Ubd>6)E5mPzHf}*qHk$FzGy99ebKsXBDxF#9v)hr@kr>p>4occ<fpUo(GG=CHb`wmBNJm6bojD4F4~rH?72C#4j8~sIv|138yI?;MID2J##F^z-Z>GW1jb=W'
    '7KE&w>}fQ$aK;wWgPo74qR_eMRQ+_Gt}Cek(S7xK2|8DuqYMxKC&l?FL7TbYp*R@j@JLJbut}AST$;ry$p-w>+eND`<HA4i9x?OTJ=$(cWA`BSGR48;sFKoI'
    '>l6?=9_k;?wK2Fj@&xeC?N4QlR{1(fooj|fwiuN0e2oVKL3*POKieI~$>>$5|I5hZ(hA(yAcgLwF*+TTCW-ahb5Pf)&^u|=>!P59Oy~8Jzu(8GV)i@Y{UBTx'
    'o_;$VL@93);#|BduHD&F3EG#J3DMO;cp(KE$>Vu`mVv}Tbw9IuA1}Pa>H%?SUnhh?l@zQg{aggGpjdHP(9roN0cwb4@*Y=-$qP{^U<PbThW1h%IlYiIss9?+'
    'mkjXQs4wEuscUJR#=SIg^In>9=ZzHdo~_PHw)DjxSg6n_AJbFAa6_q5eRB)v2qJI>v@&6BjIo$OBT|q~IGRl}cTMK6sdG*zv5c@MrDw%<z6#D-+O2$*s$zsr'
    'wR5kmF**|D_*$2Edw!g}JPcT$$d9x0;Z9uykFT4Vbfs6xbRyba*p1GBGm?>xCf$WIJHGEuC*zxRj4Z9OiO>aBO_ms3oE}a#;m%0fQdrb^T_)5AlU=}}EW72p'
    'ck9c{-V&2HJ3Z{{R8TX_OOYq@<@dO2YUVGfnUC)3MO1|=FRGE~-IWTeRgyY5)lqyBb<G<CHdUzBI|LpUs%CLV#o}LDuUJAgv98F#(&WqxbUz5eq~%9f1s@HM'
    'ATWZy$!gFsZ_E0oyUd1gS|T#(suiRF{DHBAe=`rdIMM!dz4jk@)eQNN74^lJnAYR&nDr{f3CXt~$RqVE%`tcRif_xq8+WgSez8V7u#?o4+z&&`dxEzGbLnV('
    'PlY_06D-o5q$vnivj4G=C}{K)IeM5H{fQ6HLzp`jV3W)(y>j3`Se=bZvT@09tOyi3Rk1D;tmq>SV9Sj%5HJIuBM2zVL>H9qA|JdpE-qKO+b9(sVS?Xcou;I$'
    '4@%d#dt>n1kpusq<v(WOk5T?(1pmfABIrNHE6*A3dcSpj>i@98)FmXeY`<iw+vlMe2UH{jLiaAdO1Vg)H1sqBaXN&5k~zr=-zp56)hNbhc?m%c6r~X*WQ;dl'
    '96G`)cODxzmkgxc@$kqqJP{$#BJ78GijI(Q*feJtJY3Sbv(vys5S$wO4@2|tKQY!$V6;rs(leD%#u(N^!WcD-xFy{6Z6_E-)pOz%k>$*B(MskDy5JL+SF$)B'
    'mN8e|OVM(=Ai2{Tr?YEWuSwjC+bl8FKT>ld%i`C(7@>W5;Bpjf_8{>25b3<apx{gE4G4N~25EYTS+wq$E?)!LJo)XjnQu|lab{x&<$x-<#v63Pg8z_&;<|VT'
    'Zdg~{7jzk>@<!EU8pV!H%X%FXc()aa_?=R<ZDT<_j4xoEf<%)hS@-=_>g>c*r&Tr;pFRw}9I1I?{_}bU%<doGM!Ue_-VWiv-f!MkyCkN{CC{|*Y@F<Nm`)W)'
    ';UDjcjDHAD2bcbpD9Yti(!rt<Y1@*;{v#-jG}fh0+0~QQJ%UI`84{8#rbdB8@egfw_lfiEV|fJ`)``OmCubJZ6=4JfFuFZiw^UpUv=8Ws#SOAG=+~$(hU%p0'
    's0l|Np&wWi)w6h8{bs;E#ve(e3_Z+5*U00^jfl)nlSu#z4!yJ%O;oXVhx<$jQ5jyegC1}ujfO=suN#&+qHP?@ZSoo=Yir!9JFxXvy{w9Z<So;q{>+fCGhd3='
    'O8U;QSl28s2Z;}wd1365cR{j?j~cg{9y|=*J;Z~Oca?}uhd)o>O^i*YV%8PLMH@x6)Z(2?q9<_e&U$@<%23&EuFyX-+Kt}r2G&djFM7v!XKCw6|79!4qR0cZ'
    '&ieRI>n2#?wkwFPh=GS)g}aPO?V5{^xekIU`ZTGz+8rQYfd8KU$3Ok^fBe(`*qh+9A(ls|dGG!R|GeH-9-$Rd!5eK#xewDMqm*8>kUirXN?f5tCDh0a-}?4v'
    'k~i3EmRBR^y1qOeeRVLAK9O<DfQXB3)?3hQY>ai6$kr)eA9>gTqW=^>!}{}MIt|p%=E)7{yr+58sBfNj-pj%zu)hSb)nx)O;oE;fiJc<6L@6ne{9%;#YRXDN'
    'UBcBD5uT)|+N&y<?JiDY7Zw@VeYN}c?OSB`$FGjRetLppEcC&dS$;<ejlPM&N9OWb^AZlb^-5&A02t1-UWpqFJgzWIm{Y(hChq5K9d`Qg1av6=V(ciaoHyD8'
    'RI`GE1zT6W1C(bGLUr3-*d)LX+z$|?J^~|eT<!&mPoSyDQ>v*p>+{>cfcTK><RwJOHTH=<Q23(d>Qh%U>yhofw_f3$7n+2(!2>b{a0Nu!8q3f0En+4hy*B&4'
    '!6Xl31sU=t$arlO6%y;J(rw&XMmFJgX;@GW`2tZcwoO%BhmA`&LB=&Xx$9x*vXHU5Etg}gES6A_k?vcy)rF(#Ce-E?q@si7C4ThKygj?NuFqzGb+sfLZf`8X'
    'uIlc~v++DF3MvyifRoU708Pyz{0nxj#l06bvnAOorVo92!c7;KcdR_yGBBIh853NVXwooLQ-dz0&l(Fj%UQOf2naE2_uZT|BV5G`^x8%N`=!YMi|n56hlg`a'
    'c%WR0t1B(FOZD3>T`J$)3%K{*Eu>mDc1=hjzZ@}ktr}S+mAU7ePF81uCNS5EK5l~0EFIbnjUBn#938WL&^n`0tphB>MJ+C$>cp^&*fdcryK7-szJQbS!9o9_'
    'sRp;FV`Y$F9eYBk?6Vy(^5DQ3eCiZ+cWj6W<Q81Z2+)2^8=!5*^t-^2i4Xg*x_9V}bv2}c&~|;Vul+#E{C-P}w-$!vVA_T6)E(n0qrGo6^0HWl_@C)TnFAK2'
    'Z>@m?9eYam&yp=PqMt2U22T%>iH6c0uUE(EU&SL+envT5I^j(r_`MSG+ww0?nk_2=hZ0jd@6{S2=|4Bct%i{)&KZ|$T_?MTSS$Vg4cBy2k{lTdFf*LTX-`y$'
    'at%1lBD+mcD2xTYVqG8r3Y=A#P-rVAQAt2HjgM|4X*=1l5p-^4XW3g3HY;7-0L)0Fc+C>FqPIj`EFn~`l8jPBb?sWJ-5P7z*n%15iYUGmF$)#m2&`(0%`ibX'
    'ER(nrIuTh1%nO6pl{S)#?qoBj(OQ_yL!%a3xI&2p1l4nFk(0L>UEf@4jP70>ssb-8VC~WMth(q~g%gL3gMr@^Pa*D4q&r(Nej9Jh<WEIy7O5(QAeGi=t@;?n'
    'PXu%vkX5U!t7)3g!<0;3fPM348D0d26HR$&i|y`NIlI?5M0a6OHT0?W*+w9z1=@#87Z!LvL%h*dE600+9!_H(&Az#-O+9r%3y82Ci(~F*ml9{p7slREYz@~c'
    '*kU6RTJ_+!!Q1M`{{rU{4C&id1`++UB=QG{70v==6~jPfZ+&hm-v!_Ggwp`R0*y36*{s8q7;~ggckpwADo=4ZSWMSs2(H_)iZ-Tx?E$({x5$=0<wQz*^dUVQ'
    '9I_<<wV@5Ij&v(TV51G5Mn_(UZSw29UN$F9M~=ZAFh8<#R_m(PcQzAK=;#l*gt}aS50#V|75s_rG$K#Bk_c7m1Qav6G(Ady>kN0gZ%?b^fF}7cFp$O4d=@<l'
    '^t5-nZ-ATPG`Nc(Fi|P{2sZUWMj&&~befxBkDTgGMr5UU?R9s?@K9v~E`TE92n_I`k6n7Fh@fk}q6x0<VMkb9ACa;>L|-|^_dpo9qSPw|sgR*L02o{IYzeRt'
    'j6Jch!1;vEoK<)Q$7}*i3(_VWrAP=mnhPH0V|mXB9HKxd!ugBe(j~z1xGV8)D%Aal>R>5k28fwW)+|7UwNd%tQ)OHSMS~fwELJE=tp0X%e{lMb_b0pF{U3F`'
    'Raj!~(`JM+e7U`^8R>>;50R=ZdBSk#VsX6AizLyrMP0OOtTqL%?ux1lw^>ZpsBNkWsiKXNhPmnTbLt|{42qUkBvJJim#)_p9R4XQ2Te-k|4#a@Oy$o(+B0bG'
    'Bd$nQqVQs>I}l?_yogy-IaGz0rra0K$}l^NTc+N8tt?KW``n?*4S8@a=L|i2eJC~Kig=>Nxv_nsZIKtJ$`fkHyv?bG>73L_*m}LQR%)S<>T6xopeM!ght&pQ'
    'oOfPVu}W7|v=;%IBO@U;HqCa*28xA4Lzcp;W*JM7#@DP}iDNZ%2~~ZEokG&5=8nXM6e{aP>R{~_^qg8C+EqOpV?P^rMjW#~qYBWNl`S$=1F^(|u%IF-qF^lA'
    'dc}nS`?}^o-OeGa?vEXG$#8a{SU|kX4<n4Fdc&7^__Asdd@ia^iVJ}8Sp$<AgRT1+sFaNk-4*yzHl9WZuee`DJdDX)+ELl&L<CIZ<vH@=$_P%3d==NFQgS#L'
    'e_v#Wf|e6!XTZgr!KcG796Y4Fp^SXJC<6C-S=YsAf4>4qS79~GK_9<drEIr_pXJ%U@M5mg{iB0}2m2W9T9o-bCN}z*UyA#ti)8*wx<vOUAV_x76I46i9I6YS'
    '#prLlo{tKB_!)O9=;(>!#>}MTzyZoHRCPcHmItw~3aC|OQ)OJ1cs^HgG|-_6n+l0~8?rN-@dhO5Pd_>p5-k$yOUsl?UFmmSS)kP^4K)c=19=BmU=Xf?1eWZv'
    'crPsVFH7-2{brmRUvEIIyd4wm>69Cf=6Jp-5Y(zloAsp@MP0Yj7?jCC#G=XuqI;Qjeu%OE<r+hxjih_B)hh>wB^(t+&~RCd@lwyic&MrYpuvBOMIL8aR91}@'
    '`mSn!XCOxBI-yeq<Fp&zWy>SdQZuD@1io<?uTqj?%#Ql*{8UaX@{m-Pe}w%z(mm4fj@ac>!wS?Ey``nAgj^{2tA!4HxCN2y8I(pAxko7sRNW!x|3+<9g4Xkk'
    'V$#CS<>u^RWnZ}*@t9`4P}*4oGE;c|^^G^=(;c3m(<GTSGxP=6is-P_6dl|6N9Dg)rH2|<Jd3YYOMx-fUSJ%n3M6!=^mtQnf@W!(Zl#&i{TzZ&1{Vd!jAK-j'
    '>*L=bJ1ui@^8~gbUO4A|fZbEb3zoBO88(VC;Mg_l61WNPsf>*_JOOX_&`6}XcJujsU6ShKjxwJ=nu6jsDma0W%t$&}u1z*R8?97(Heqf4q97X?{_DGFt#(Je'
    '+H+oQipk0Hs!rx0-JDJ|A&N=Jy%F0!LAw8KfN_HU3U4bqi$OU+OKN=;D5<fboyDitXv(aPy{JG4{L#{%gg7ck@M+wI%LXpz3<M}D?{}S{DLg*CkBGTH!9~4~'
    'MsW=Pyno|?Y9wH7=|;dF`CKN%&YSG0T|A^vIrDJ%*<TlSD!P^TXf>0a(vgdF%zYX(Dib(~EQMv%c<p)KZr5u`)t(H}P>tH8Et}|god#>6g?8ysO6ENdKni!g'
    '{WpNA<Rjd7^4YuCtY9H(4r)=>Qcc3Kae-FZD1$L{JK}8U;>y4}?ku$9>uz)39cL6qF<%rQ3-Z_icLMcpP7v_|lj9h<sd+ApVH2oB-tg#7f_HNh{&#bX^I<=7'
    'YZqZgKn$O_Z66n)82-V%ODce+^I^5COdvlr)Bv|V5pxi&pa52H|6E|)wmCwF+T+UIEGTs<-Ja^MKifuv?sT7$x&ux$b@78|uIC#+UorOR%`{%E0XF<jK6@pe'
    'Q8%`iYhmR9Qv*dB4Qgn>3p7Dg$=7A@*!wgZlY=UpOBHj<q~drgS!PEnVM9aGZRG|>d>=T1>6!4hx%oIMsVU8XZ|#+H*&t(VDJXHb?O;|O#hR!ky81F%Mzt*9'
    'XvYi`ERWi;FGL}#^A;ODzZV?P8GcU3bCmi~3CHc0MalB)LtN$-SOTh)fy&lt*h%@rM$AAvcsVNDkJ5WVRBnSRtgcq5<0kVyd|@`~>h@3A1T7v4Ji{w3s-Buq'
    'QZBV(DtLq=R{`019!T9s94O;>u`tCFzQp#)C0&C_n}?rFV|pYu3<ZP23n}c8GiI^aLRBp?7HiDX#e3!GA8@RUFKRaUE}5AzuL&pOQVp+XB#*hv5N!ZwB0u0g'
    'U#%T+wG8nY3C3y&vl%B~$dVD(x9|`L6VGHjhR1A(;PX9Eba)um-m~@UC0ZgEcv~9%HA|ud{<BJOLp`OCg9-&jT<6%>Ygh(-zRs!a0|uM%GAjd6Qv*%|B}-$x'
    'okW(A@y^&h@Vs$SHX0K~jiv(Q*mlwE*ueXNH%81i8py@)54`5_lhAah6!-%4bImY~l2k78C@IAVQ<76gi&S?w!ar`Bq?5oF!&0#&NDTNdHfnA-eQpW}tQ{xt'
    'Eb10wl{}zvyo{KO$QpYuH}{@2oDDnbYQ}T(+!#okSG$s&c%hU-CX4UF5@uZ45%XOnBGZ<DMpkIr&A1kHN_9k9m!NT-kVcu1F&9N@)I=JKQZ2oeS~eCIp}G%U'
    '#YIf9l4^@|O-j@|=_mzqW@6PS6hnJZ5+PP~VTR<ZvMvW69v76Dp{GPUu@U*#0!H44h8T`P3CWTV`)WHjK%}||dN&kj3XTic+v^07%hYtg6SZm@RViwVPfHFx'
    'zohdWelxS5Uy3pq=wxm2<AdhLRIW8q5<>1!`bF%Y`MxL^LEL|S*{FT-JjcC)LNx}Qz;Z3GDoosS&_ldP^9$CwnS;qPD^v#IjBUQWIjdIf3#>T-JOX$FumjxR'
    '-opcX!{dJmw!I|XOUj45*z-%Q!_&uD_l@dCjY63Xq=)BWl2VzWfiZ~pn+KnM-bAEoYN1L!Rnje&(CC(F<<`1<q`qr1wAL_G!h_^3S?XGb9EKPm&W;LMsY6v6'
    'F^Z6+4y@FCO_g7>-0&?(-vbtHWxrZG0Hbl{Q*bIAiA0eg9?(TET$x2mZQ^*u)IqxS=WenjQ6UvqQJT9H-c%9OG40b5OEA(M0c|;YQ)L(bm^R<KmW5t^fy7Ij'
    'Nw}=gdm-eueR0k-i?U+<tSZLkz>5kjb#~aiCqf&7Dt9F8ET}^xQOV2C>4%44pob)mrqY9=ukYhqjeVi1jofd!MPgD-TQ?gUz9Q|2>Zr>vE*7VY2egE0TszRb'
    '2|*&1{YVuR4Dp@rs+}+SHbO`ERFr>cKb(`x21EDiE54d;h&<`V$t(07=}hx5t;N-R6cHo6Mc=>twY^2J?$lwv078x*3r`UDTE-~{RxW`Li{9=AUJ=gUhiCDI'
    'Zl0d}?Oa&8VoO-nm_$M>maF=N7q)#BBS%JGPJ&?OzP<eNtC!EeeOtcG-d-MtZ!?`BkDomXjy~i3clhM+Xmt31zIyt*$FJN`S71K6kLUGpogp>`?xUwqIZ);B'
    '!RY9-iPwVSNI<bzyuFORZ1kBJwFI?cFWLR<VITqQEZK!UCzE@@(dVD{Iv9-p9?H(tOcQ_#KTdjrLXt-sfK3B%d7^;39QXCct%xljTt;8{@K5NC^wn>hnjaiu'
    '^Dq71P>=+Ee?Skq?B7<A@1sX|nn8xb%@Ff$rc^L@Kyv}a98FN6I_oZRlRZ2_DInR+?lwwuR&$)h9H%xv!hb%+e?G^59^gM;;6I3`d5Hha@Sh0(iSeI>2-toU'
    'e9?Cqx^!u@Cbo-f{)L>H-`V6-X!3dg?017~r!QNDPKdz1=9=R0J|x8gXmR-8lj55MQwFha6Q&z~Fg-D8WqO^k00HrVDZa6|!4RL2p8R2m23fKrx6<{nJK>dh'
    '8o97Sx@5qUH#BdIDa+0VAE3W58f+fT^Hg1cm%HvOga65k<CO0QqoK&|+~)&QDvoGq`GdZHsr^Ctx3rvh6FhKFk=d_%qv3!XOM7}(a4de;-6Jhxb1S27N%hZa'
    '&P(NEvQ39E9PT7_2SwQ_ypdB60}3moje&ckKM~0Y?6(wUybjwQW+OCP%(i=yx?|QJ?TU|FyH!vK70!^?z3Y_!?e*@o$X1*A5G_9tp%p8i>Ixmkjjf?9=-XKe'
    'MC3)_nxUS1r+Oy>ES!Gc2-xa{&2om&Rm!)2q5KNismUrtD}b4sfHtYT<Xe=6z1hbyx&@)f8&zg$Qs56Wll&NT<`j3*nAFfVrD=5(#_agID(A0atOPKw;iRZg'
    '+~{a^xhPj1mImmulTh)6p<>(%;NPZ>L1siWzM)o3m%obP+f_B?8z#6iuU*~k-)u>-noU{9`!F2qE1e6dZoFEVG}yhCzzqZBh#WN!t44pkf;C#r02nq7;PX4A'
    'P>KLn=#G){M#N8w+I?k5A&*Ae@31Tk;_wO8{|Am?)%a7A3R+kKB<@Q*dxjaT1O72!2!<(dcz0jad*P>?YQS6y-%!uG6S_=`P7T-RFB)tJgw!f%3#{V2A(%X4'
    'Jg&isPpy&ZSQ4C(-Zl@uKIE2Hqxq#jzv?jH`1Yf#<|!dHSzBo}v{|j<!ohSIz#s>m92hV_CN;nm{_P0^3jQY8@WJ1V_)YqT375A&XH^XPGINuLzKq7jdAd$u'
    'f7CfV^)_z<A>}j=%1@l*6b({EatXv+ViFeB@`ANH{I7iL1A1nB8JNy@*T+s&B#yjd(M+Q<T^X|qaP}KS<LTjKe=xt|zYiwf-l6yCV0du&5yutfqcb}1jKla6'
    'lwi6OPZtQlV}Z(apHX4`!K1_f>J2-CVTGbsxg+Wu_$CgnO;scDhqfMo=C=QLFQ0rXEk!<s1eoV$Zd^JqE)N9&8Csn)hnK(>IU1d4^U%j=cNHtGjRvIK3nKwc'
    '9A(zP&2kjQ94c<U3JZ!L@~xW|8@W$p0}-MF8Fo~)W>R1qfg=t@jyN)8g*D(tloIzMgHx_u`7vH`DZAkcStIVv72UZb)vpnDb0gzE#f;=1xHE+WE-Kh4$eAI@'
    'UnsoEzh#W~6dBT%(k@&Hh6Gym{hbwrSr`Q$h8S-B0cA5&QGiz)i*-0Id@`MvbNCZzJxrIObMoqhO;I{)6uP0>^4OmdU<M*QuyH`h6j?F)d}?6gp1=zR?gbbX'
    '&lRcwjTEFTe51s?MVKYsETimBJF;(z%SFp=%jlsmC81y``d37KvS!hd?g$KsS$6K^GuV}3efwt&kBDOD<jwT;GV;k9j)X*$#(Y?`$+A^3Gp%WPsd-Sf4C%@r'
    'RPYY$6v>nXaS58rm#LPK+mSMvHewR{vfqpW8%1Y~H(M4RThi5JB5{Qj3Lt=Mql+8oVg#TP_qZ6Hqf@~^o6ATyOL;uzN+sg*&<LZ5s3zI7^AynsdtjAQsrsC+'
    ')G@Cii4F7j&`u`u1tN7lwKhsA1k`s9TdJ<C3>^qZG}XuVbl@g-Evn|5qQ&<tR9N3Y>z6NIO<x^9|Gk|%1LqcAnj>GHUQTrX8iIBiGyDwiK(DA)_JDrhL9f!D'
    'RUJ?@6}&s0!d5}=8>}VZ#QB7(iQ}`CV(;o=k&$zK-*@h_w59>|I+Kx9Z5o*AdzSTmA`?nW>InHXIyA$m>6=G~T!|Q@Q%xgo3qyL$zZNT2WgU$en+8Rp9lR6D'
    'K#T^W8!;k^G&PGO8k6eKzaMRvMjTfSD=Yg=({r&$Gu)ZR-jbJyVJ^SeWfvpd5$!Gdf+&G))aN1jK=8(J;D2xMDu}PcDjtiAmpMH}xPO$xuF{!V=t*g9RlFgh'
    '+_qcAwG+NbyKL@SJ}!GUtQeqk&rW(bf5yfBsH!;jPV0cb-hBP6cTWeW`t4~p(OqoW)Qvsu-C?yk9m=3wv5ot((H4wDB4cqI3~%x6TidzY-p)R9UjtSDHT$;%'
    '1;(DW=c_7W4e);0-mU7`7g#k?cba*t_NCK>d2JG4C6V+!Uv^(V&Ae@?vuuFCtxBkv0Y<UNIq`hZO|~4-oeWKKcb7IeZ%MkPQe997!s3#60kjx7?ye3MJ{>*y'
    'e6r<IKWR_PE3e6=HgKpeP_e~#s>FyR;FVH<KJ2$$GuTds(Xakfa$>CS^3)vCWb=0#wiSn$#^+>%$Zg?|ddu4;p1dt1+M{*Wf_1E7uv;Qb5u%pCq<Pq?BMEEA'
    'nl=8Ob6kT;CQTJf;@n2AXLt<&-E3QUa(shKtqIts((|rLwhx0Z=}+;oJvFJhX>GBl%Lqi{)6wCB1Kc2lHc%iF&<M;m9>D-N&C-LS8eF5Q;_rB<)5E>5CN3=i'
    'YB$5DUO#kg%Z`9oVA-_n06%;q%3V^*L<{T6b~8eIg`D02)xzw>y0A=1G_@}lRG>KuHemvApU2q}wz(|AX@O!?4c8XdD(1RBR0@9+El{<S7Voyp${2inh6!F~'
    'sh2UG`1%>=;aEDdeRunaWeQ0pR{0Y|5f)FeReP@O(E4CA<XE6)6Wp61L@Pt*aLd+k%PU~WK*8_L!Pw9cEaiC8lV-<&<Fk>lNyyRoryh_>&^SrNNs}z}*vOGW'
    'f*px~rwn|Br%a2xsP8SQ{cD*qe~sPVD-Ahd15Gc;q)JMz0U>5F@+y0K_&4Iy^ZIYnR1iT!)0d@T5)Tn9+>!O|pRi=rFN2Jr*)w3g3uM&vPOv4wF6PNL(0HL6'
    'kO^XFtfgq$sFcC0zqwMZBF-uIVZ#4A`A#UV%<5$Cz}NT_HcRzSg$e`&9N<-pdI6j(FK)TA;q|4(&l7%ov|{otD5hPLo|xST`LECN*^mY3GNt;8EU(4#N*}ng'
    '+<|@~%+kgaPMBIG;u=7@Rwt>~T+?sw{L|rQfZ5i=&$}Kz=z92tEf(XHG^kRhARC)+8tl5}B@kji-Q302*=>he!`*u!^-f2n9<{=EyA+M-#qLQh)`l26lW5u('
    'FY?TTz`5U^<NZ;`ErLAY>3tO#d4CdYst{o!pV<HXh9UO8*M2EO=Edu7;QOh+qk@;wR#yxZMKn7R?`^maTIgn6iNMs(Y_qE<W8imN9qw>h@f|KL?w95|t}k{r'
    '-e0^~Jl<T_tovGH^1~l=-fJvg_0<F#T=+{5_13}R(a~oIzH|8bm!BPYcP|TM-|CyjoFj1en|)7U$-@0-^ql~L?)W7zHsOi@&>B3Y5RuP_qTx=p!wByHVrYf;'
    'g;(ybpUQ=v*seX?&RCwNWXBEa^}NS1F`WKD9pk+_q8pe9R(QaFxT8}TMf$5I8VY_rv8_WAg8t8B1JrSNA}$AkSB;*ea8I^cRC_XcrBdZ-*&n`^e>J{WEYj#e'
    'h%z{|G|KAJ-)JXAj7FDrKIg-GiseAD#FIOs8g6`|pJD@dLimMQtI|NSXW2@;bep)7A8}=P<#&~z*^ejWQdD99Dv;_2zOs)ycx^wxCaS8D{0kmRUha<MUkxCo'
    '^Y?g7C4!RBdGX?p-#x>-5401vAfH$P>fp=cS0_)8pN-i{gjb{Dd6Hn1etxcNBAsEeQHnxNDenz$=$gT%lfeP>703B&ckn7qGU;0jiy$n|im<HW;c<CJ8}KFm'
    'DhC|WMKcVhQ`nu;sql0bSmR?Fisl0hn7ed+EUgl}#EsJ3YH#mdg;j+^I@1Ht)N?rDIP|UW3%TEXpsQq#CQjkE{u>BR6IDz@jM2#-mvLGI?#s9YxNHQIEw8Be'
    '&~2EPKdfV{)LUS_1t*!!Z+~83N*ugJb8k_`=V2Pp<FbGHM6`QEp?mhJ+=<3b5dT3a@3Np3-_wTq6hJhu`fs)a0zKxN?J$)cC_XeU1q;XGN^U(-G*A&f64(~;'
    'WjtR4?_fIRSS$yx={ie*tA==C*t>NlXLTO-V?uJJJ>2Y-L2N!x@9$o}c<x-^$NCdece+24rRH98PTCEMXwmuu+OrCdXw``)P46*`1D}{#YaLMWLD`1p+cG>4'
    '*;B)AY61^rIl7r5ca~wbbYB1Nc<<=*2N*K*_{GT|Wk#|{qC_@9MFrS%lg~=rj&Nw1-KtuI62uaYJb;t-GeTO4fC9^QNhl0(GY-={1dR$C4i(?0*A&Y&MH3rn'
    'wDX*=&|24vFNJ-x<C6}PDau;(s+I9b`eudu2jhkY)XK+*3Y8z+XmO6QUG(z&;h|1sXJF|zH8fK+UC6Cew(pRDf#P*N%?NP{{0<G>v`pxc5rk8b`kIuqX|XE$'
    'xs~fCY6@|94PgX1p)W&h=!p~*tf-XA-w<a*pY^|Q4u9%mg3kij!L(Y2Ku{pjAbr6>FysdsG+tE>i}$?YGQNxwfX1u}r8?zv3Ui<^ybsG$91cGn9=NTRxVNXG'
    'YTqP4$!eucg=P|V&F5QO0c%`|<8S|uuOCxLgOv{@itqJ%(A1%dSAZKQqFGOz-%`m$b#pZ_tMB8P?cE{t@K$ao+Us{i+HI|}%-wYMN^erCiVjQ;fOvQNli0Ik'
    'r&`bWOgD<O6j&?0PNJ}xP-#GM0a9zsJCn9>v|bgU?$ToTaaNJqSk04!1Gaol5)F>LUH2^<8`f^#`%((p?G(Qkulc{fkFWTTCvS!%8SpO|+Vpi8iRdQdx_1n5'
    'f-Vh~Q=-n|K6&-(1>!?5^#~xkocpw2s;g>P)e#8Dtuk0gJLY=eyqkT094^GHE%i&l_~Q2tdc859-E%oym+2e?{fUUeef8w!s~3Mbe*D5{3Iz8b|MbsrF3Zj4'
    'HG39T{|e?T`?Q7ii8cwEjT#a;w0e2`?Gr5gsoQi3&J(-pc*5RqZZA}bh98pwwX~z*x+pLc!H1_5iZ}611;q-6Jm^N(;m!^`pOVdGIt6uWIz<t5Iu-HZxbCnk'
    'Fqs<#Q*Y=00#Hi>1QY-O00;m803lq@ZO>3?3IG5X9{>Os0001XWpZg|d0%H?bY)*<c4=f~ZewLGaCxm+&5s+m6~E74!Ptixq0%^YnzWFi!@`ykx3;y|-8d;0'
    '!hkzNN%W3}6OyB>66AlW;X~m9JsG|9s(-BSk(}?5c42fctKrAv`+mPiKK|-Sq2!Yro;_jNj^um25!pB1qeqV}*p8+=p@i*ta`;ykb4vbtxp+%rk!eYZATJir'
    'e<G66bW9Z6;`oYFNz~ypfzO1+DV6l_&%=M13O(;Emtu#X9|ci-o$(cqDY;y{nZLc7lb;Jls3JQi&A8n~n9{P)g``|P(L5JxdH8_S%8SJflNxrcgrr;Gg59yW'
    '&@_P|C2k}G{;2%9;5$KhmcX7wgybzAP7BR4jfV@#*KF%$z%9)*91Q~rO&Hm5r4OGau1N$CPpSD7gpmwMq#RDCWKA_Nxhb|Z6Cffe&Ewl#NDW7?b1D@pzc*BE'
    'U{m?|UWv?GNwFn4)i^=i#5sJHi_~7(HF}@(Y+Wu{<eH0&rk<UoMZ$HIi1@BtU`9Oe@`v;D#l_Y9MRb0#c=_t}{F2N_;AbLZ{+ReYQ=03-(wgkP3I8-W`t9K8'
    'cmB9P_-B9QJzu<=UqpYK|J@!IZ&-ZG5~Q(ZXdF!=O>a^btwfQTamiFJGDUYRjdJ(^)A(bLwElcB8JLFF3y7~6C>Zn~tvE{)g+t)41yj|ck>_~{TY>pi&SD*)'
    'j;2P#V=yVIs{R5;kt~V@_+KPN%G8wH2$6yiFKMb+n;~|G^jHEXi4{-Tw6e)H`0Eljy#*zYre+g3#XB2E=tygDEQxM(F+cm^#jC3`7e>#>il!S%RxI9tr$Rhg'
    'N85-3SR&TjAr3<HF~ftDLMk}wdTG9S#x<vDq=3k*bhi+`o__nCkvxPzO`@AUcx*5lg&TI4fb%OIjLd$k5IYY9>}P9FbJ^f2O%nYB(DtwgJwHqZO;l@r2-!j;'
    'Ebt4xn*7Bd**$zkGNB1q=xa2KS%6f=1j1Q6^%|xiJuvbPtv^S#1pY-Gu_k4KOT=7JP^%=xmWZ48Obfp{1gVB=rURc!%~v!w5`s+rh<r6`>b5@A8X%;3&ax!%'
    'FTX#Vz=lq`FgA>Zv`!9*g}SUsbwN|~P$cEt2((i(;>P@Aig5Fgd9@rtA~W-DFoZFl2cx6Ro-+yS;53^nFtp$o22FV&OX0|pFLQK8`U&N}1C01Cr5`>(gp-`5'
    'qC6CeL{4J?X+cbhPySGzSBcz>Gmzi#g3$#DJE<518}(xHKG|(`0&^vN#h_fkuiQ?tJHF;6PoT=6OS|ozG}{Lq4>cyd9XaD5r#O0jyDTl!$!}Q1$Svv^JkTl!'
    '^O^e@fd&<%7l?|ZQoTyBq^(SulPF86<F;9c1Il`wxb=Z!%zDR<c}}6k5OHgkF{pY&Zi6Qnd6DGuD6O-~^=u*#1rVOCFx@^gmDRcrHLxM6qE)HFWT={PJ9Jb+'
    'J3WS)t@LrpUc)RcsXL)akO{ek<ozq4nnqM(96R*_v|va8myeoCK(FXB;u2RGt<5PbiDDQmdha{e@p?|e(Mc?q50oVVng+5#>a%%I!RMCLXSJE;*EJhU$ke|u'
    '8H~tmMtpOM|8O>H1LN_BPg}E~1?rsX!MvsYQoiN7ZC~_-$d3C)dG(YTrC589+u!bV_Ahnsj==x{nOl19Y~Qt0?5+%9qlX>p!P2_V9N;vTTL*22k}rW6;Mwl*'
    '0r5gD&=5SS4vS?=S&cP*?LU33#IjdL2Uwri(7!>r6Z9?jiKR<^WwO4Kfb6UMR^!9d2iN(`HVmMxnC7%Bs9T#9sI4b;Xm&a332l`GSac(jGRjKR#`3zHS@uil'
    '0F!SHpR`C!K4|nUAI*T_w$_s&^O!sb&TUWhQM7W02}ujS0CRD0SC{-)1`Q1YEhGxi1>sESpqN3|4sDjcaugyo>*YPgTtoN5bX3EVULgjJxu5kWxo<10=Fj-K'
    '0iok^+pK*?7x1_L3?1kFymAbT`q@Bew6msj0>@0ZBvmH>_Qa%vRX2Pucorx~ODqX~gLH_K{<6+{6)jhImM58S|DlDN3AT|~e;@T=LD%6fSe-Hwha|CY5QPOR'
    'MvR{PC(}py2bdQSsX_imx>MQYcvi7g8g&j+f*t&_v~U!M<kZ|e*f3Gx3~EJxB~V>*njb#FAr8e2@%^Bb*|gX|+BETWO!8qFjI?aumUrr%aFsHdvc2g;nu>&>'
    '=}EuqxlRpVILNzZm{Vobp={E!o`m$fe$-71Gct4s(C5lRZI;X$C0){d!{Z@+TOnsHH$1U?0MWYR#>c>xGgUQRZg3r7%GcS}+#hsw-kf@nmo}=WYd19C8ASu7'
    'Y(tThXx4sb8T@J+=U%_;2yI%9mRJ%C4SYpwCZNd4ePl}(gECk)cmWoYvAywln1l}Ek;UStH?P~pnYe=tzQ?lxMJHWB9+NWy-Ip|~pzVrisO6B+h=_|6oDU>g'
    'F^>2(VH)ZYqQ(w2fCEifRW+D2Bxi-HY(e6~=Y+3;k};6xvB0bZgaz-Cbkv|c7={j?pwdw!iINI}xpha=2I=amriLPSG0QcXn|}~0c+m-CC$U8{)#Lpo-X9$P'
    '4K4JOX2RF|oI!gUkHRR*K#5TVgMPDfja^ltD`)_|_;v`vT}9x5HzKAwZAId`Qj&m9(5|!%mY&sjx6-tIHSQg}UpmeyGFIPD9p$T$3BQ~>$-u-J`K>y{SCFr^'
    '6m`E&Cb)7^5<-(to`zpHt~C*cOikEX<{C5I8>nfm`NpbRPP?Z5?k$3t@6$YS<JBVo%h8wYM{~NoqneT)jPtvY5f*ia8mldmib{rIamq5+xsN)juGP;2%va0+'
    ';085Y&@F0o;3qLU>fxZ4tabxl0zudBc3248xOW=ZVQkp~m=<;Q_6{;zQn8Kzl&*OVHG>}3Y?3zQu9qY4%K+zcfQw(K%y_o`|MPK#6L(&Vmr4`8*l?Esz+3Am'
    '|6Qy5YE=>2b3?X1`~zDnKoW{nZ%4VgAS>Tb!hGL(dGNo-#*4LJQr3Dx+7eMe771crk~(im%|^dV-@Heu;>MsTZg0I3cU^P%Zz9I_@xscr<H|xzyvsIs2o8S5'
    '2)_{Wk{^YHE)ReP`H|iD)mgSf`Q5#TY$^0NuD;V8`!n}g6`sj;ftC0iza)SP6+;(n8m$Ob6h*F><RMKkt=Q#(kLrWo3Cqz8pHz-4bNS@{g_DU3)`<z$i3R6l'
    'L}SQ|udpIV8hQx-D1|cJOv(&2hDK8Gn5kL6`5kURH!RI({!8;RqwqyB?_M5vFZd<i@VnNdWKFKIwFC~0l99*qHKo-v0||gRWLCXb;lj{%&E}`o-icP(t?Fkv'
    'JJY+y_8Q<MSX`R7lX2r6WlXNXPVT39xWU_p7v`nLjE;IpCYKzwKfkzGOhMr=HzuavS9=vI4GL=9YPur&)T?)zQ<7qv<MR;e188Kb0C}j2IiK0rI1}QTo;@A4'
    's`1x0Dd9GkhfQYsBltZ`R0s+4P84AjM3HM(kUOxN4s2|Uy#E1EO9KQH000080000XT+t@Kju9CE0AyGI01E&B0CIJ1UuR)-WiD`ey*%5F+&Fgc{S~t3L8Y~-'
    'x_dS|33^crI5Qr^i&@+7Tz0d)4S}s<S8-Y;X>}>P+vunKMc$k|1QTGNf_y>$Sk8r{NL{MRPLKhnU82ZC^4!nip}u%>+Sb+SwaQOrz6;8`W>e(9K6(1|>FesR'
    't*o0$1Z&aA;PvZ2{o%Xd&GWZkzkL2(P#4#g4BBn*&FioK6x^s>WI<YNgQim1Mg&=rLPIS9LY^v-Ely5eJ^p(Uh_)#zbuVE2y~;Px5M=6FR^stL@U_b8Mm24!'
    '3V^o=z7{JH$oDdB`Slt)26?e7>OjEa6#O`mTUdn%N>Mi=SjnIkkAH(vFmaIMn6iLI`Cb9wDiC=iD^*lm2|pIN$rH6Li>d*5>rzy;Jh`c07c1CsqqZ{8Z_RTY'
    ';NSZqmuB2X)En4=dHlI9at2X~245HmZ{X2%Dl^gCz#`0Zy=fbj*{Alptcq0DwQaexKXH2V`(BkdDw8KC|McSRi(pAp%#sA#k|bJGvM#cnoJ9-R80`1t`H$bc'
    '`~mt=_tPL0?MgMtsz~22%DeF7rx$Nue*4eP`yHU_<}N|vCvvA&KuJkGPfk|y239R*xXI|^B!K@a*|b$|@UeimU;gGR>HsSdtK|Bwk@YN!7906~rPjb$vq(c~'
    'n{?(wG5B8O#k-k7`2zYy3so10JJC>kUCMMBZdI14TBb$5szU=6xLH+2j-;O9CjA*c&;$M#GRub-mM#l!NdN&gaN;bAyUqwHA$F=^1R+n=g!5rH+_$*S<e($)'
    ';fkApX#o%LPg1LU8T>9dbAS+miYgH)a)V+>M8(lLiC#+f`ZHNa2LM;BWCa6&V3jOxZd580u@frOtG+IZY{uNVc(+mMW)?bK!zd`Kz<*tvSMEITifWa-lh+Aw'
    'KqFTG_*;?H(&>>G4bB&ShtOXWh+w7avdAC*wv!o4a;?@mY%mq5CQ8XFVW;XAG!39S1GTaezYYEfvw`%1rud`028~eSE>Sbk?4Sxj1?0sdq}d-dvs7(POcDo0'
    '+mtPcg{tBJ<Pedz47FZrNH5KIzh3-(7=yY4j4ywvT2KpssoSlnZj({~YcF2`yT&k8DoY%LoB)b}nl&4$8)v2kGn5emVp9PO9efM3zo2(7s;a1F;q!r_Tge^#'
    'mKEwn*gazkm2;g|@Tv+>bRYi{wQvm>4xR;|(r4Y=QABe(i`m}7-x({7TJMh*m=w25qFkgUDMeH-U0JHrjob<(<$5(o%`qqSjYyb(xi||Qnv-6s)1oBGYhG8N'
    '?_qr{$S6=1Xr{_yT|IszvTNI;H~IKWAb>!-G1C$DL=k4dU6UGcUTONG=<_e<9Z?qu2WF-so~4FChdzy=W53B6<LD&p*w;`_PatvyvXX$#gPx=zT{t_W4ZOI#'
    '^2StcN|+<1jc5hIN?0$DNV}bZPI;qJudCdNtQ9Duu3jM#JKWC`64-kNySF32@Ndxa`$ICdRiFW31Z~E?pqD?Oes9FK1U>*p14CaUp)0vo=#{L%3n*n)1ln2_'
    '>~t6rz&}~BMvp_{KA}IT++b7Gjk5xph&&T8yR>{Y)GjeQK!CBwe?w43ki%j?QD*7@^L60CHzH<*uAqN_=__%qGPM#Q$$8-`t<a9Y(n<>d5=VfvkzL#tfYc%f'
    '^5vj5=snpy<cnDeMi^xFSHD`x29$a2suhyiOT$1{3sIteoP7up!xa!AlliRQD*~-??(b^!zmR4|apDz(q8Vr4X$UeCWet4aZE%aMF&o+SoG=odo}MRXXJ`2T'
    '5ffOXJb<5I&<5_SsyD9s{UZ25Y_A`G0Y45jsjPr-K)Mxj5|NA@Uf_Zo0q$;%y;9`D7#vS9?nMAXUALgPz<Mn#R8aaMELq)%6bwFjNXfMXmqUiY7e=9?b1>*8'
    'Zh&n<V3nrpdEsrhsqQWY`!|#v2X_VRgl-%upTSsWCe)uTs;C5Ay95E|Hwrvx5afWNEf35xMV2;CHzHrl)gb`O$qpKOSHsl<t`BYg$uc+u_hNMEW>jC{B0j@w'
    'P(!zXoxLM(fCbx1kDw50+pdZ>SOG9l5WsBKAo_sVxCF1iCx>8~;G;|HS%aZg08fcc4t6J*wS63y;WV^HeSrZ_7%kpa3aohp&eaTC7OQq!)>@B%_kgkhu4SDn'
    '#U4ZqT#VAR{4#nL{v{8wPg<;0zFvlHb2I;kFmhH$9y<d&G2RnOg6~y#$k3b%LV1&^^`=P>-Ndlk5o45#w#GPcIF-={?p!^;8(m*)?z`8YvWRbGRS6U=P#~aF'
    'Iu{6VW1U}BA6TC!_wb^DaC;!vKHCH^A+&tLTG4xg5z+po9FitjmR_LWUB@}x+iE4kxDVKdIK8e+1-~!2^!c!-A0%t!^b{S$@AoqA)SF&2cTTtH@?JtrzF;Xp'
    'QHsgE<ORo$s~Lpzxp6Y%p_7RQZ$7UihVx<EbIeZ}FIvI~6#cw1TuBaSM?+YcvF6Yf{P6U4PF?0~x6p+~kqs?d`$0>fYT{@NQhcZwG6B>}0BeTKX^3944=1|v'
    'u*z8m?asmgQLT4NfXbcFcSFk9oW}wqF?bE(l_(q38jKMghoFX`pFDg7U3CL~Otom<H@;dz`1<9Pvhh~TjICt=Ssg~mB|+()T~aa`6NtLdF<wqmveOlo5Iv~I'
    '%FoW?;M{7OBLEKlJkQQNw+e<_WM*G-Q6T(7_ZEg_qIvwUN)_R8g3iSCMQm!FQ@dR*gY)6akF%}&_8C~dhuy)XAg5bUd;sIGtwbwZAKD}l6y2U<b~cF<2hNbq'
    '^ve=cO|_N~2f)%9%+u`lC?Kr{Jq@&1srZ4)9D?;yrm%{k(wfpbJ74YScv&l+s>o#R3m0o})<k`+u(N7G>-p7CHS9i5H*hX<QaPCU4k(B(g0CS`#b}^1>6hyY'
    '2mr#GW^Ju@(zyR5U|{ru-+%x5)gpKWuC55sb8f-3R~i^4RX8<6_McPQltu?7(j`Q0WTSRsv2Rz<x_?*DVQN>Ecn5e!wLkPHQrL~cY%KI3$1W?xs_sLM+z3b2'
    '7!8X&l`}g!4pu5{BHvx*d2Ju>9q$5X9Bx>15A$%0V0`c2cNPq*P3x#3P|s)jNo1|;dE2F^>q)L2w;UE_Q`UnlHW&^Ef3P);ISLBlaj}*#o$icU1M}4|RfN`?'
    '#9-PYA-)|OKjJ-7REwxO;6EO)GtQBa>&a%}XE~2usA`vY@@e6z9Tz(xr)^yN{+&J*5se_#Emlc!{WB=V{mNgPmm0=^GQ>nrmY6mh26do`Yva8(1x4uylOITk'
    'rih+LBtMSe{K2#%ea2?@X=sj%5}*dzwLHB`B(hFTlr*R@Mx|rCCpJVtzh^{f$X&p9C>_376t^q~oTL66mqKQ+n2AZxXfl)@v-%@vKxF}8b%~6PyQGx2HKmNg'
    '5Dh43=46;v-YNMmJn5x0h7+N`Xg3oNV*NwD;ZK^(E5I!14dCFSjh(XtfWLeEhzZM69X6xS$YFE_0ty4elQGfO2P}?4$1}kgkNAXM6de+dXAoFeJ}-ZuPj(y;'
    'c8)7Oy{Dz!F>u|vC9P-xd=Li{2;chg+F5;DIdQe=Osmt_u`wQ<2r`Z0y&O<2F|+QS(KM(LO&fcV4E*WSr{Kplm1qj`JDgJ#|GXVw;~@}WJLfDn5W0kA>CPK;'
    'Um#dW#R5;#iAC$Wm8b<Tuk=pYp$tr_jU{y=LEt4^>`>y!>9K4dBGepah?5VY^;iehjwNHURrOXh=_V;E{0)>_`%54+;{2?8Jtc$h(ct!88^<~7vWxu}{(#<g'
    'j@<|mST7pa4<4vdwT;<CqYY9w8AD+$&ztiZQ}5ehVgeEe89?Th=XbMy7sKQja`8Mho;<4N4rVg3Z1_%8Ibt{t$q<AS{Xx^}4&*=MaSZPyI)Dsr1VrGu%nETr'
    '+Hjnx9Mu_0@KcXqUL1F5a>^%pOyy7N2%)uWccased9Bm4_Z-h-7BNsTT4tXGJ(t<zE<&o#J(2TSA3FGTVe#2-fWmXpb5jQbaACPW#u5c|VZnOt>E#wQki%=c'
    'xN6Wj>>U+L_jFZ5P7Vz*hrsNOJ7>ji_ufIWUx3l~<281=R~^Q*Sm;yVu7}&|9LBOV82ssjJr<;%onjGZ3GaE6eDa8Lcq{K>i}D1Ie<eyLv%-QvxcMibR7+`S'
    '9ik#80E8DPHg~0*aYw6Bsm-5;)eggRR3pFiBg%ckft3%i0{9zFh=+p`XVn(ZT7T6@cS6>2LTQFs8FJDgb<Zs7^VS$h8F}V2p#xR2tHU&PKgBvoU{0o*CbBV8'
    ';q0DR%ch4er4|x8366+&h*NlPR~`xVuAqw<#;4HZ!w~7<^h5MEJCBi@`CatvJesD3J*i5lccM!YWuFIdLRt<Rs{snfQR2)?z?ej`zkEbY4=-Tm=;xIy5x6N0'
    'hui>)b9BSy*_Gi(6P2*9aJEkdXpU!L(t-y~Rbe-6X7iPf_SX(3`Vd7%>6npns0to1&jvK8iIp0)MW>jnonS2b$_X>HZoH|)nm7hq0f%>P4HP(ykN=ueLD#kf'
    'cNR~=v>Pe`Tn3IN*F;nW9g!(?Jpr#c_v1&bI^)y8S6miCG!xoa1tq<O39*_8D@A^biMb3&Uj^1vGJ(yulvpAP4zXMdT@yexrO*%4dR#?XD@wuzZ@K)WsHvnw'
    'uet)l*SzpF6I9Lm-_V2wDXLzW&30uR<Pc94a>zZ2hyKB<5j%+r)IYi53bHP;nDqt+P8?@~yFx?!q}<1DPv@!J+V!3>*G17_fluiU5QlQ`pPVn@wQr6~2!3u_'
    'g#D$K!YDVXhVXhdq5c>w3`IuJYNH?T53)|A9HlWM)7clYEtYL~7Sed5S&H~jUcym;W-;cta2Tx0Sj4+nY~tM}@;m{9peJ^}6G5J@>g<ez@J=WBc$kYZZ{N$w'
    '<P2td<hc9h#(oEu)5lpVa?Hx$l>Tz`RQ`!IDff{h>jRT&AY);G$swT{N8n)&?7Nf5&>(}nYYOhJ(e7OLC}C5l!}#}le^ifi84^$TcH;P9XT7Vw?VFt)Lrsz_'
    'K1kKz>a<d2QyWyr!H0*)jrvSceB`pEU!`yyxTzX?7jVC*;W)^E5dzzX)@LFIhe&swn82ThILYea19^r)cz_D!a@MObjeCWoQ9Sc1OUK@iSCq#6g3`z-)3VZp'
    '(Z+ZxWo)z1o4h2`JM5`Qo5lD%H5qrA**%Hb0R`IpHZR_xXKuAWEyp`cXA6L`+gs`}QyMcfS{n96@P>;Yu^!F%{=%dNJLiW=2Sih;YtWJNY$NqGAF7mG6;wUD'
    'u&h#7Dfnn&%XVkh_a@`8-(n7{XTFCShyJteHt;#)aL}YXM;_zA%EpUeZ1TNxSfFn-^tq;eFXJ})h_imzMG!tiocJf1uE#-db(Wm((!dh@t2OLwFjDsTSEFb{'
    'J@Mhe4^5>Xm71Uw0|l&8L<XNh{8u+|CcJp~Jw-t~J$$U9S4VieUW~LG1W5$H3zF{s?;zuvull*LI|#Gp@8ORL$KFTFCH{K{|DKbSIcWmy7^_?#&pI#eychWN'
    'yCp&GrCUvgb|gF7_aTdxiSpt0qHeb{FaO#d5fAdI%jIo9kID+0bp&TxW1F0f9*#*4=@r2oVl8=1yoFm2_y!n|l_IPib)cyeGYweALAC$zQ)XGx+~I8xQEu*_'
    'g?^|MUy}Kxy8;?JG=X>+LzFpJ!<F@@V%ix;7Jd}>iWAHm*craD<1V`~S5qYqrib<!GPUO09)n5Ti7uUvSB%dcBQhpF9_?q6ZiJ5~%dkk<ZGtF2eCP@|M%KPG'
    'KRME9w?LG;@pP`u=IUPab4=uh`r1zTwaFK-QQ%vjD`34HUB$}TQsnw#1>W2wV-N=d9SVUa4a3jLE1>RO5q4iLI0?Z|NnNy6iVG3dnyiyugL{sp7a|%?2Jo$s'
    '-bE0b+X^qp`9pOZcR6F(PyJeVP+t-ZwFC^>`_jDcz7ARA*vVN9dQ63b(-(XC_jUa1JcG9rmw5Kv;hFIIFXaB9Af5;SF0}JMHbWPJm|n}}foa_E(y{Gsgf}^K'
    'jAq`c&;`V@qX#w@yN!3AVCkt}_cIRtw2n(oiU91$54{NGVj?<;Cqs{msjwsVVv38A(DT8&{?^hJH2ya>#_NI&h6$Ug0MLkr+qOq6jLJgT{A>S_$?jlL6wbBd'
    'xwv}3J6`FH=L23lptm@W+UDrR_#^zdXY@!y=AxzpnprKWMwz^M@AfP^!8P53($ohXW&E#0$^Xb_P<P}fCI9iTtEey$O?3kxr|eu^&d;y*dSmLwxM3Ya*q}EX'
    'P~z)NV&ly4LPx6OuPwam4wTE0T}LA<8r<MTABu}@8+@>P461KD9-$Mg-kSpuw-U^cXuzz3f!AL6<?WU0GTA`IxJag<HlYjA2uGq4C)hU<^LoI)ZOt6efC!ci'
    'x1sk>E>`C^>6stcRdQp2BiG-V-D)(dF>U~*!dJ%p?ren-8(=a(N3LNIzjf4^2<@n<tp93CCY|X4;#hoi<T}0ktXj{yZ5Ts=AeqW5)5SddSA2C67h*(oY${O6'
    'T_ZCxmHfIVwc1O&bd|={W!N3-piHxUOCYdUbZMUS!qsy6iltmdr|0sklRbsGdSX+Ps~^3CCf%k_no5!0f@Zgt$-R+oPlsO8)*nAss^A<$+Z1y?&j0hvH-W^%'
    'Q*~XKJN?v$FZ}DXom5q63tYJHPG9z%y$DcoSjN3{FT}r7%_c#I&{-roh|j{sy(+u<e+icQ_@OJADJK`f(TgFr2j+B?@Fv{RYqlQ|&;?Vt7_ZI3KK^q9FZfXG'
    'R5^tB`SBxHuFH|H4VaW50K)J|+qROAS5f&mXaGj4@Jj=vnabYRF{sWG+v>Y*rt({RTgGm}DHsgH#m|MxXE)&o`YH)TvB8Iu@ci(XJnUwtbw%-b9X!&?d{kxe'
    'XH_CLW*WJ1_&$v34mW;TqsW)G-^(}2H!r^Z?)eWdzKQT&-Mv#z?M?ga(yqOCt@NJvGAm<V^Wo+6X95J?FEG4;{<Fw)bTQ)wI_91r(<xCzc~Om@J&SxW^<MXs'
    'W}4~6Jz17s+G!7jLBW4ND~3{xXRqBSDgrmbEUjqOZPqM5cwwm#iMf#@9h+(tVKh})eA#Bt1@GRHhs!qi0@FRrD9_F@Akw?>M%q>w%c=|$9q6L%yQvOJw2Ph5'
    'NSkm~G>^XoR32guzzfuHzr{+?3?gR~FGZjIz)zSMt!K`xoq+bCV;!RcU^Z~}fPDvCk4$vak;s<a&KTeEO*~R~YwK=1HrMQnb-13!XE0jfQ;9dkj{gsJ1zkqt'
    'v+5c8Q;y7L5~0j^SkS)5oOz!e8VUN1%^uWre?~OUAtOU%37E9fk(+2R&QE{DbYRL!6O91~EA+3}woSnN6qDGW&cvJ+WxC-i9*?ZLZo^v$J<x;tLOXcsqXu0)'
    'p6zNY>K~Zrw*rikW=c_FqE~-qZ1G&@tKQ&KHCssz^U<;-7~4a%tw$}y3acNv`;5P46H}es5~K5pZu2=KcMixss(W|g4;C&^+m3$pX!MRrx+zpD>*XczWsV?*'
    'L;r5H^*5ufU-i>aJonY)+VcVxY`zlJiZ34Gg+dB@mLOE<>w;v-iN$YZRxZOI>w>HDIq!I(Ll)A=c-s)mj=<?z<A<bDMWsGlk+<}XJ1kMcZ0D=Te|fD_nf$>R'
    '4vHFER5M&TUz4=Qg>(H4Ax$t4oPBHleOsGb-8&J06Q<UDc~_WQh$E=cJ{uNXVd0fi`#-(P!KH7@PO)Cf9|%L*3-1CwGg%HHssbnB@gtZ?QBTjbQevGKc*Z+Q'
    'Kt0=YuxL~dMxF87K18CF4jk)PhXE9QR!j-r=4#I#f$M=1T8;0W-pcUzKfZbM_Qm(#Pr|f@WzL4>C_&V=XRfv9F++@bnj7;pGOAkh-LwU*9f#N5_bu>gVQ}xB'
    'N2}bsjpKf>ipTIB<GuHD23KXyylQ*|(-{J%g1B5rb`o7(hF|@1IGyg;(&br)cl>STMPej?Pv>oT!CM&rj2F7TVTd2*tI(q!U)Dglw2GLN>u9j^@zw2F*!W7u'
    '=d;ThD#($`pX{ySxpA9!)Q$TT(hXzZvgrPs-k%=se==eM${sXC2k%i0zH!3b9KLw__Vq<bALolHVp-x%dcOBPVAU^u2|*o^XdU4puEcBMc!D-`?-;HBEAMW?'
    'PwNq8=&b4E{LGc<!B?W3)ms;RAN6}hW4g!Cht|aN9cgNu@TLzCG`6wuKZ=zOhlfP&5jx047Xy%$JJm50umEzvBm)eXV4w^Q;*L^(liJAr<k)LAR^4Z7@w1NP'
    'yRPVhrFAGU<wCgPV9`&nibbD`&)o>*j4N4q?V~qV57f~?JO>aGa^aJNx+e*Gx=9l1_=`SGp_&={ztPG608mQ-0u%!j000080000XTp&jLV17*i0PO?;01W^D'
    '00000000000Du7i0001Cb!2IDUu17%crI{xP)h*<6ay3h000O8001Fe&u!08X$k-U7asrs7XSbN0000000000fB~sZ004Gna%pCHUuR)-WnX1>X=G(?V`VOI'
    'c~DCM0u%!j000080000XT+t@Kju9CE0AyGI01E&B00000000000Du8USO5TWb#7m0VRU6KaCuNm1qJ{B000930|2=I004n;00000'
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
                  bookmark_pages=None, route="portable_unspecified", transport_timing=None, context_record=None, fragment_recovery=None):
    if output_dir.exists():
        raise FileExistsError('Pasta de evidências já existe; não sobrescrever: ' + str(output_dir))
    if not docx.is_file():
        raise FileNotFoundError('DOCX não disponível: ' + str(docx))
    # A verificação do payload acontece ANTES de executar qualquer script recuperado.
    start = time.monotonic_ns()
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
                '--output-dir', str(output_dir), '--profile', profile, '--defer-package']
        if not check_cover:
            argv += ['--no-standard-cover', '--cover-exception-reason', exception_reason]
        if bookmark_pages:
            argv += ['--bookmark-pages', str(bookmark_pages)]
        proc = subprocess.run(argv, capture_output=True, text=True)
        after = sha_bytes(docx.read_bytes())
        if output_dir.is_dir() and (output_dir / 'execution.json').is_file():
            # Registro adicional de proveniência local; não é log autenticado do host.
            record = {
                'schema': 'gd-portable-bootstrap-2.0',
                'bootstrap': 'portable_gate.py',
                'python': sys.version.split()[0],
                'scripts_sha256': CORE_SHA256,
                'payload_zip_sha256': ZIP_SHA256,
                'artifact_sha256_before': before,
                'artifact_sha256_after': after,
                'artifact_unchanged': before == after,
                'runner_returncode': proc.returncode,
                'route': route,
                'bootstrap_sha256': sha_bytes(Path(__file__).read_bytes()),
                'gate_through_bootstrap_ms': (time.monotonic_ns()-start)/1e6,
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
        if proc.stderr:
            print(proc.stderr, file=sys.stderr, end='')
        if not (output_dir / 'execution.json').is_file():
            if proc.stdout:
                print(proc.stdout, end='')
            return proc.returncode or 2
        (output_dir / 'runner.stdout.txt').write_text(proc.stdout, encoding='utf-8')
        (output_dir / 'runner.stderr.txt').write_text(proc.stderr, encoding='utf-8')
        # Carregar apenas o código original recém-verificado, sem nova auditoria.
        runner = folder / 'run_gate.py'
        if sha_bytes(runner.read_bytes()) != CORE_SHA256['run_gate.py']:
            raise ValueError('Orquestrador divergente antes da consolidação')
        spec = importlib.util.spec_from_file_location('gd_verified_runner', runner)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        response = module.finalize(docx, output_dir, route, transport_timing, context_record, fragment_recovery)
        print(json.dumps(response, ensure_ascii=False, indent=2))
        if before != after or response['structural_gate'] != 'passed_partial_scope':
            return proc.returncode or 1
        return proc.returncode


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('docx', nargs='?', type=Path)
    ap.add_argument('--output-dir', type=Path)
    ap.add_argument('--profile', default='institutional-v3.7',
                    choices=['none', 'institutional-v3.4', 'institutional-v3.5', 'institutional-v3.6','institutional-v3.7'])
    ap.add_argument('--no-standard-cover', action='store_true')
    ap.add_argument('--cover-exception-reason')
    ap.add_argument('--bookmark-pages', type=Path)
    ap.add_argument('--verify-payload', action='store_true',
                    help='Conferir conteúdo incorporado, sem executar auditoria')
    ap.add_argument('--compare-source', action='store_true',
                    help='Também comparar com os scripts externos da distribuição (teste de empacotamento)')
    ap.add_argument('--route', choices=['project_auxiliary','local_reuse','integral','segmented','portable_unspecified'], default='portable_unspecified')
    ap.add_argument('--transport-timing', type=Path)
    ap.add_argument('--context-record', type=Path)
    ap.add_argument('--fragment-recovery', type=Path)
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
                         args.bookmark_pages, args.route, args.transport_timing, args.context_record, args.fragment_recovery)

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print('ERRO:', exc, file=sys.stderr)
        sys.exit(2)
