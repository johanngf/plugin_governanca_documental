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

CORE_SHA256 = {'audit_docx.py': 'f61cbbd432aa64f3ca3e62424144d66aa631110df7f6b18334c3ff061690a825', 'verify_gate_evidence.py': 'daca09f877cb1b889fa498ad266ee13c946786fd7f18209fa77547a359e02992', 'run_gate.py': 'c65c337907e97146632394de963b654ab978bdf64cd6e074ddbc660113839e97'}
ZIP_SHA256 = '1a39677d2455298ea2030678ada761afaa9e2793e38b93ec8c34b8ebd47658e5'
PAYLOAD_B85 = (
    'P)h>@6aWAK2mk;8AzUT)<*CwS002~60RRmE003ciWNCC?WN%}5E^v9xz1x!8*p(>wo?ii}<^%{Ql6k3%%cLNON>Y_|EK6!h?ea{D%>W572_*=i05C7g%7}iN'
    '512VI{W|tUOh<KupFDo?YyOG9WY%S0aUrR4RrjfGrwCwQ*WP>Wbzh&{J6u=g;Vj7x<LtsIuIpu<eY$u5{{2VmD5>)@37sge<8qZ`cYm(xWF9)P^Xk#-$Il);'
    'hcC{PmyiE&`10i+e)oL1xA)@i|H++dJ%e)fI&sdzI(Djfb@!(XD(1eEWK|L0{X3SrNUC+1`p!j|CQ-=mlB|x;$}n~Q@aBoXhfifu#<lngoz?NGNTJcn$>J3}'
    'RrE7=!qqH^p|~^8vueFcqP%nl-{xg>h<}`K<C!<)!L9NrS>Pm~Qu*CFxuABTZW%`55a+#@tctv>;qzG$mQ^gD=XsjO^E!bZ<f~;^Ez@KsAKzDbwznwrl~aT@'
    'esIKxSMVqcm8!uauac|6_*B*9dS0uiYt_$(q*x@Ws(7_ZhjCrT@$hLHuVCzN;kOf3&eOMhd*3>N<K8Umx)>cER`X@N3aepW#2M6D<mD=?;juhByad1$Wj>Fq'
    'D#^}P>EX%I(HDoSFv)J+y+=DX5|!a)yY}8E&a()H1?w8Y`qXzn%rgLa<-mH~{qZ7Bs<8vB9#-(N!bO?qD}X~XOH!(0tjJ+}kwka@k<DQnE)%H!ml9eU?!A5b'
    '_%|<}J%03j`s($|ub(}C`UXZkaI-v%UEgtGpWzO~#R}7d^0?#ONyocSJKlZP@$Pfi+Y|jxA3cBe=nZurCG&a!OEnlY%3pjs>}Unve%|@^i_W*d?0oyB>-kO_'
    '7^lahiRbOT`R7-!UcP?&^oa?j4$$p8^}0yoL1Rwd-rimmFJQ}7d3q5~VY}cq9Eg9t(VheUB?~x#wUbmhxG<Zm?>=s5&w-;TUU0e0X%CBA!vD%Jsbc5%VY-f='
    'mStWJ+*ff4mE|siW4o^CsOM`ZV|0UuB8>8p<HAhJxG2>KJ!%(F$hyp&#_Wb?ajl0cYwY3fef)O%c9y;>zk)6544yvz-J^p~fBD7Xvo|lDlV5#)bmWbki@0<a'
    'd4~80Fj17xtHT#B-#&UX1@Izt-wam~Y}2ovzj{4=^Yowo`RR+tPic$Rv-C}Uozgai-^Hs^{CWvZreT3kvm{D>Px#UGX$Gp+>-_SoFpJ(KA7lgc`f;8%UVn@K'
    'zMmWQAIE9>rU>V7UPYN_StNda1;`*SD}1V!^5ygJI$zg~7Je7X@jlP<bMf<4`FI&-XE7WLp7HBPFMbQNy~)B=Jc1>U;wykw$-jIDU*krIv-K)20iO?SKzX;Y'
    '2rpqsD_A?g_sIobLbxoiUX?x~c|=0;1%Bdt>j2i_YRuc>?g#5?fg5GG_o_WK9#+?o+=4*soX2tTBEG8W$MYnE6)(cG_^UDw&%cVHdh9Gps0{<Tgp23$G3<&m'
    'PaS9oUcv5!E3B%p;*0fa22gg2uOj%cjGQ{0RjS0Jb)Em_x>&|p<($J=%FovhBI$3-uyAtN9E&u+e6`NzwNvLb5Pk@u9<FQr<f-xdg@c>O38VMxs(ziEEo)e9'
    'r^>?OZT?M}z)#)^xFiVB8fFOlO>7WnmEhrnDsa^F5XBaC-p?H@|0F5-LZqihX>yj~ZA4GA{OT?C%A;S`DUA2|MG8pr;u&<9Ef}~Zf(ROce+spWhE<U!^}wTT'
    '@G30g)H!&_rwwS2I$VX>GRI?Az^lB1!yA@&e_Fwnm{)KV0l<hd)WriY1m2t@-b||D-s_iu2j0B>Ul}9bxG(TdOWhHi&qqM<z_D|Vj{vi}zlp;L;Bic!9>ac`'
    'l?i_QeE7NNE2Jg<lci6ZrB95eK5c$Hf~IZ-rcLvCm=5ajOyE|5x!}dHWT3dWSjRg(IG%_)2<>UU7-V@A+tplm_&!gvL7Wb;5MpB2r40`dg}sh7h6xZ^gKziU'
    '+V#94AZ)n5G~N%RDQ>|j0JyFOA7t}+4x0ktc1w@gpgcYwhWIOmn|k1Bq>fhvydK6`R9z<Za^MbukZ?T*a29`on*(~_Z`k9ZYgAW#o?_Vv^!)Vg5a}!&Zgw{K'
    'FvO7#@T0)^&>=Si2w{zTlKPYP54E-F%4t=VmyT;)DAbOC6<j9M3b*uh6&3^h;^S2WH<Osi?0O2PE-=Z+Ayf?4X-$L!!b}Yw>%)!eya0N}7$~(jaAO=L;cD!#'
    'nywO};qVQOoL^hxZhsO}F{WcIXC=WjTmXIu(-e0I)iu|pq6t-Wk;?DSBBNoL36!xHlHhO(uP4K>0E#jiRG#iPiF_cu@uF}lm}?vjs66h{RRtKq+EZzq4WO{+'
    'Jamp5yQK-K2<RIi9P3ytQWCkX<4c2ZnQ}!I0htJ-L;-cAxpM<!yI0=A8vqI5dFMuUe+$IGhq&s8v4k(e0%v!6G-=J&nx;etJXV1{2i&gD)v7qo0^A+~B>0Sr'
    'f&XCBuq0|X;W{Be<u`Z~CxM$BHFpBG%dKLQREAcJ-oaHstByMZmmMh>)fIkBDr(-|yMS>5{Hm(yJHg&Ch?;Z*gdqTbi7f^<I$({?4vgUg<2Y#4;Vx#@z-K_+'
    'MK3cw_*tvxnbk-OPTlKcSK_5|zNh8CwKfESnO7Pww`mQ0R!q2~GB7QSnO;$=yu+v<|2;PL*#^X69&otH0qNNI8*UgM2%Kx&6sH4s6~52QuVGBMsp$bH0`HT|'
    'c#jXRH_`pzg#ztnaM{o__;Pu)j~ALxW712FWF78Ux`b#+9__pI5?6S^ZJFy4r+}r^&Xg#CTG_B6aH^*;F}yXXFoUtaE&%t=n+TnXizSH{3&hjR_Z0T&!#B-?'
    'ClB1^5?LKQWVnOO!-gg0yN<($--lrY2r-E?oVt!64Y_d)OLYw8R<MsE^<3%$NK@E)l$sS(89Y22PLsYK@O|U>F1U98;<nGnd>PNrr?6`I84#4qYqcD7G#Xbe'
    '9SrEYb*SunW`N&eEo%=~!ypMI8Xh$+vOcV7-Z+<GnTfj?m;ia*0G%Jxp;@?3^>uP9ujetclXT~lO2oDK%EteYYEQDYJ`W{M2=~jTt?SbHt;}`$u&qk<p>e5y'
    'kT{0!lMgNQ+_j%t@S)|YfMuPoGa+J#2t)*%ks|boo#O&<?{0<*?jyV7aE^Qp?uIlE>p^3%o^$A&Smj}Quv!DIc7U7Xp))*c&=;LF2CcW6lsS_dZf$gS3%hL$'
    '6a_FSA(9Y9&F?l(3J)_c?MH#O8>-AkSuhQM#9j-ld6G<t><`4~Bw*>2OM)N!!}3v9B}T(^G^6hNZ}D4iBjT&w(iHEnK;BmfHPHcLKK^O(8RA}J+#_zY9cuBd'
    '*Kr;3AOuM0fyS)H=BdVMq@DMf(T3`u9*1*4nTtG)2A*?|QJe8<3-zmaCN*dsvUn9r0iScD`vX$f+^AR?Ua5`JLxIQxq&El7LO*`YEIx7mX$`f3(Z2%L2!(9x'
    'u#z%26afJ{9O8q|yE(}&0G9#={SME26_<B^#HzCd<@#pBRgBoSroAH1%+9b6TB8>Ghk@O-4zfRMA+X){v5XQ_cL2Un5Zkg2efR=zs>UkdD?O*58ihCm+DY^>'
    '&JbPTfW7X4qKx&85FPz;<RDat<DAE7T8*7~8UjO$*CCaN@|Y=wC`NwKfmZ^l<3Jolw!^*0PoF=Z;vLQcoiv=qwmj!oD1*5`Cf|DfWrrZgUB+P)m+k7aJi4}P'
    'x9iS<Ze<ZqzAlrvbY8@lvLE0>lMo1)RbPQtV_|_HX!I%BLj;!~Fc5_1r7dOitT0-m6fBCPuny_9RK6gj%Di5uIci`46``nLB!K7RT*O-ePWh!J_#y$~I<lK#'
    'V4KZQF`$Fgw{}C&!8}Ztd5t}VP*SV~3YzJaD$)Fw#&X%z`;Kvzg>IUbQ#Xv??6+ymD=yx(nmdd7AY^^pKJBxpdjjgq_Hjh<43_a63egVas=$b;9jEpl4^HkZ'
    'wa0v8yXlv$zOa|Pj!Cd;bY{LT%9xdefB}pmqW@5cn(Yy#@fn=$(CGSBu~)%Q&0LN7bI`?CA#&soinSqJt<fto5VVlk&wwaox+M&{(su<DOJdO`pW`-#n?Mc('
    'Qdm2u_UG8PacqYfNvHwU4cr%B|MrRN(+G@fi29oklZw#(fMu)noM!9Q!1J0^uHg0sE*MFsOFR?LY;k)HpeTNCj35twN;Z%1+K#;5{rmSH=Na7g7pNwRo#)8o'
    'A5`-)DQdo*NLxDQ8<8~4X$-d)*#!Xf=5Wx4d(_lpRI*522n(LBP->Xe>9w;8%X1(K`C!6GE-T<q&SMAm`aF){#*0Zu!yAj%y<)24pR@BUzeE{69OJ``R6uaW'
    '9`Z=8<WQ08ipx3ytX#&ZM|Z?sjN}ar{cIgq0C0!M4AJzfunY-A2RJ&?rKr1-4<L}wQIdt_H4{;&*`djm>rAwP1`iu<3Iut;viA;w`UKX#44TrZ7EL0=+*MF%'
    '@gKDFM7%z9_gQ`+UZ`i@L{+(A3lTvRbTj&*+i4MyKx%MKC+pn5(D*@e`q<Bf+`cFqa=jpM3khGBc7rM)8g@x;FmR9IxYs4(br;Z<=lNRDC5KS|*dfra`A52k'
    'BbB7l6pkb*h<vm+F|f~7pyhA$X-CnUIJ#G@BY(A_A`b`l_CQl8QfycSr?{JJY;R%wQ4@h}6>G~;Qv3ebAq=L$2-tUmc^{0qRzpW&h_(U^*vjvee_6f1E!P?d'
    'EF?(tdQcXnk3S4(ECNI5rld7p61`3ia-oC-CVp+qz77^*<*@U8x5-Z<H`Fg1JP%ABdpDkXM;_W#dMXb3+|%I0|1PZ2w*Y>D$4if0L0zyigEYL3%Zi1#KrBNO'
    'rXoe&@C5A4;li!GCzgWY+!BsRWe9WtXBb!8ZOf170{0jBI*Wpi4bdu(Ym0@|x>5sHv9|P!-Uhu=TvP92t+(vMzSDd4L<rtI8vqPd#kLm5CXkL@Z<ywnaS5nT'
    '9NU3=1RoZ-QxTah7NSR_dIP16B;o_<U^udKymJFJ4ANv!OIX0vUDh*6lE8=dAv&FSr=w2|O$LzhfRS8B5M@%wK0iI0cm~m>EERamVAqz)v=(>RU_J^;>%$x{'
    '^~92?0+DvbJ8o7{b5{%#s1>qZ8~`P*fV|G(2h1By=ipbB05wfUF7N<*9C(fjt?W{#h|}DW7dC!H^AO-7q3egi35#Z6IH<>L4=#Wb{gY}Cu)GfSc!owX^o1z7'
    '7_g+F?goYzO*#j#a9Xes9N`nuNK?A)s^ExPSOY$tsw<fJ+$y-yXt(fL`^fYHTkE*I5{1%VOY?@p^=>WkKND)LYgo_g69=#&d<CY8sl~_4m<SSY6$+vXMvp@!'
    'FfFx->KG0L(2XHbZB^wYHOa*a*e-E2Z0HpLM~JrFCR@`9gbs{@{D06R53tlpLN<io>Cz;c-l970nS@VAR|0)XN;=Rtdb1N*q@xi;LvX;ZZ1t7i_T0&2|5VbB'
    '`m6v^4jT%<Lh2j!RMdf%0iELfbd@Ncr(p?&P*xPkdw|B^+sci)ydDYZ61Iq%WUI1wcw!7>9s}h*cne@7!x3NGka%V*)(uC(?BKL92)ZK}@$(K%B}!yzx-W(2'
    '7S0%`K3dpTeYqDHAR>8sm|YJRRA^zKGNW8mz=;D|;Am*<-WJiJOWV*;ezC;_ixX`9*GO1X2>Wi}-^#NXFqTu0(bo+&ayuqrFEC9oax&uJ((xiDyFj%0F3aRB'
    'K_euXUUC+%U=ZD$h(Iu8pJbs2x*xcVfSfD}$dP~Y*H0X_dUMnnsnEO)W)q9nM||)l?}+yAA)3DnF(+&#CE%2(;1lP!aa_QXkbxu;oM=Xeqjd6x(bE`VgUd`-'
    '?AL^Es(f9}V}<623dt3n7h$pG8nkqt^4cqeG@%>6Y{STn4Reu{2;ku9TWP+o7GR8wHGX)rp2=^bxGyfAF^!^825R}@-Wua)NwpW=nAb$U5RGX?aGm(IZT86('
    '{A1JF1GxR5bp?){WmE>Ixx762y_`JE=Qk|GGl>IiNuOZqiUDeH6SdFPjh5uqMg~cOqtvYs0`}_$LN*%rj63Z~uEhy>u%d*G$%VjxL<Ho*FoP9`2cJjjq<Mbs'
    'J1ab(yb*waj_dibF&Tl^%Yv~O!IlRoh-$uZ)wv_IKQYGl*ccM;FDE3`G@mNm@rI}b9<RlLg^vPL>oKjfITVD>8S#?_L`i@ICM*lJdUz99he8k8n4Q<rJR-)e'
    '&1+U}_byo8q$vP^ZJ`B(xSfC^ZPIS~_|H3zzCP3wwivps<mtDBpwW~&4`z9u4q5|I<l~RU3PAM;F}EIXs~1CTDMeWUf)$P)9S3uuS~s0tPX$RC5Z^m?&dPiZ'
    '8?(>&vWjc-kUYyAxJt740LrgdnJEV(`92B)le1-t2F@st{B8|*f|Cf#K{_vl?8io%!btNFU6sz(`MMHxBuo1$gCceYO#H!}2V@7IMlB8X^!8Q?hK~IK%PMz>'
    'wO@YpUg_wS<`|s**bQKG-7ygpDLm3kzzYBy4-XGY6VUxj-=~hywcr^;y*6MG;!Q%JE6&2gqP*+mL110>N=>Syrlbd!=am}bi_iu^*E=|tu)$dyMBkB+Xq53D'
    '9`h-J4Sl67Y7`CJY!Q8W8n!LQMz<s+v;z{qw68YY4A#X)%Za$W&74|gXagnw+-{C<fo6NsS_F1ZFpvO1)kG2m$3iZ|YA{cUnHaM4ZJ>|>e1ubeS|$g_6FlmJ'
    'l3I`^<MPx?Srdx{u$Gp2cZ!#!jRF8&vGq&djPoVIorb#{*5R3wOwf^F8Ur166va5|G9vC@7ZadG;uj5oHcntCYz_WOpUxf`l;XCkU@O~f&=y5!BLwt59uw}Y'
    'v0y@l{zM|@&bHEg9xU9qq<3|0>g3i3YByWL?-GB{?|w+v_+^ey=-u&0Kne>qm`ZNl?z2may>K5Z4KzB#-2H!9zRIzO1FQ6{+Xq*@A4fRKeHf-QxKSGgw>-*#'
    'PDfuHO>RAR)AArVy4SC3kBm1jp-?790@r9A6}`PD!QS6r!zjpYEF?M+0R1;#B9C?hGY95OSiYls74u`%7p#c3M-koLN{-7?4|$z~;j5TAbdtUo6?vu%iZCjX'
    'v$O5}yq;!?dFmJQ{9KT`Mb%x5FyT4_T)58c(^hCAbi+|2()KEl8vt7IddtaUd9~#@8uBp)!+vnwziveUo!W8|*em9VF6l^@;v~aI0L@&3W?uCV`4i{0u>Fdd'
    'twk_BL@iAT2S({LA8IC4y^%|;)O*7XlMTx$i*$n1szc_()<5%f(%S^~zrBfKQxizCA!{<(H^#GXG~8R0wYGr$3e)R>5h%I&HHdma`&YY_Hb>vTQbJ!mrHd6?'
    'H?0HE*H8H3!G6H&jATcz;aEO;j(=V-hIiksPvS3++y}5V9t7|d{c^Ezjk~YD>K_4=n#WTy4jKaRzFLAeuaKsLmaMmBok~)Vh#FjkmY#4^pIPm9i1x-%y;_sj'
    'u(z&d#7}}Yzf0NES5<J673+((R4|kxT9-o=S*Uk<JZWl#_{O3#E$JP-?X}e3I1;2?jIDwTVlCXLrM%hDl7c~5Xw{AsUE)#l6<ED(Z4n6#Sm~n%fV)f$;>y@Z'
    '#u09h%=q|`1H>DJNEdP9cOR@01_ZWPpnKVE$;8HnKXIN4-p6+oi`YQNELOy`6_=(-O1%t)U_q)mwsiHiCIee2pSUe<%oH4Hag2{uVF0y^?g8VyNaD-kHpnYz'
    '(B>!hmx%%(TmwawdOyw1F%W)x=NKP9V&|yw?>@rjSyFnAUAiS{mPT#13Zq56Xq5)(Gn#6QmbzG|HMBCrR~inb)(AFE5W&wDx=KgR=vvBQUE$lYVc2o1TDcb#'
    '^{AVG)ov?><Aoq#eVBSYUjmhi1RyaITC1>=Q^w9TEiDQxSw+SxLT4j*QM`^H9G`qC_*B;8SXZv#H-+={#tT>}hJ<%4b-Lwl5}XgoD2+{HsGN4ej7BT1)ntQk'
    'cYk|h#;P{eO!tDOJHSp$&W7~6Ejf?##^}FgTz?DP9!>*zyN_G`Pn>UKln0Kqs7jF3hGZS3QtNt|mq|_LibIFPAk_KU8DjA{pzB$@p${!RM7PImiH-$vbZFvZ'
    'BKpw^JeS%c67~-_vMq|WB*ichkHV5!*&+)&UTw6iEOoc+zZtCNlwlDV;_#U?YT9Dc)QzKrsuJ4{ddIwVV;e*3H+R}_rl@<Mca3(o?f+_r)@O>-xw633Mg5oz'
    'jG-=X+v4Hs+RYhXCtJs4Y%!j8r@EuJ13mUmJ;$za786Ag3}H<q*KlHm{K0}+d#FnODyw@+6uA>6p~ujtX2)-a0v#WB;TN`Jw@bn)yW+PZu9O;`+=-+n9Z}NV'
    'p8+T3ABokHg~0WrEyS;+O!tH1agRxW)?rwFMcq>y87{HzK6(hSB^Hmy+jqypx|^*5;1JBoJ!a$VSTT~uei9J^Wl>by^v8%V0VTbM$D^%Q4%IY4ucr!K)iPQz'
    'OS);V6ARWVSSqy1uHo0sec!pyGZZ&FcI@4np24VQx(HK_hIWW?eT0wHMYv_&Ob$zNqdiaC_G-iO(Om6?Gp0ClmUn+-!Q|cFVBb|3o`)u_SONIBjOQ3SV^9p^'
    't0CNW$rS~5iU1(tck37>zki96vmAqau~!Z?gg!ra|Bg;SO38-dIXn|OKu<z9D~@*33k?|w!9@%BsSv_VXV)}4cSOoS@z(QQJ=-akcSrh#&!*Yc6uBY*i&jBR'
    'mAj7(THj5RRZ>GM?$?b_Miklb3fLx!P(Y!Lgb2JM`xYtEuCz?MQe;NB;>d@}X)emEF{1*2e+Er_$9|Mbq)ISlN`m9<;T7VPcYi@oFyDZ-S`Xmtg!2xJN4V+?'
    'ofleA8>`rjJQ}&f2^EX5OTNRhS30pkpOE82C8ZS@$4PIWFhg}f1jTS7_@%@>ky1#qq4Ow$g|GP}ASBS}#|SPdLVzVJvKNB6!fkWWh%q^Ir5hd9o7YoVyfmt;'
    '*gZZ_2>CgBS5TCxGm7pb5XC3X<1h*VTCh555*T)Dy>iGK3Mjd=BpVKgRg3_x^Adgo<i=13_Lzu$$O{jL<nGTGaVlEI=!Y0NQ`B=X9%3|v4xulohZB?adGrWj'
    'jC{paBHk0i7Ko-L1!bSeMikhcBF8{$VO@q7Kqtacy14sencxSdc&VHL9N3Zb_T^)&=)8LL&C}OUzZNaZ#i~458K+3nWeCv1pnQPaaP4L=nGl<+d7mU@D4cfZ'
    '2twTtj~I}_{9F!LhpW;CTeg)FhPMjO&@&gvjzt<h2I8n;Zw*%u#yC(hVMM97WboKT`&2k^Tw1;k!)+R#<b7@^CL{Xnu>&0}toRK};f~1s;MUt~@j$W@vBq&n'
    'KZ5b1?z*qvmZLYVHDIGzm|`SGisbi(w*&_>;@w)&X+eTOhf~->5cCtSG(L<+c1lymKr1bsr!{2&+s`-Kuani!G*3Q9${~a{L6KVwJ5AHtj<h-6!Vwpiy;w`e'
    'G-~VX3{di}nmGG`EV`kWR_m=b*`-U~ysa+LM%iAJT^0hVIv}5@rgzKhF{nIR5)@6ACE+N#>)PwGVX?aK0iWnMgceP1)Lt@mR5c#p7pxjF&acv}$EhbzGHq&c'
    'lCvq^1!cStrs{CT=X3E}8onQ?(X#0*4aLA)*mJN@3#~%$nNB7#Tpd8zE(fLiZU(sb-OTm5CSFj(XAP2-hGFUwSApGxK-=%C{lV$KysO^5o9ugy7MnKQtI_5-'
    'APN*_zw*)yRzo7O2gfqBpnKmYOJzxEXrZp#EfFn5r!w^2RMw-NC#DJ4K8!YG>gGn4z!+{x#xW(#$aov@LTl2rO>ptVk?C4IH8T=9Gv#1UO0tUq)E>wpr?TFp'
    'F$UgNO-(WKz&HksrXkzgAykb7AJsKf|9woJhN%h1kpRRE{R1!H)`yEc$wFze9fiS-9F`fjq6gT7*@%P32DgT&uxAmkiu&4Ge{0Pv3MPy3y-?N{maFhXj5O1x'
    'G2v+B{#Me3_F`@w8dRGyrxJI>9RyUVdbyRP72--AN25|SW2WL|(|e-E1kllQIE$d04?t8^7~ZPPkdSu{4kREBu$#);G-qA|Yt~}#IS=&vkC;4?eF@s<ZU%wq'
    '<o2)!7>zl@0st>^1=v4h3l#x_k6unfnj5DB-)RLg3_fn;j-Uu{)+?f!F{XQ!03FX<5c8xX4D%&om@Co*DQUHq$ekb)ECL%7Q#Kaii%X!)*Xa2#{T`eQ==3w`'
    '@wH{PyUcA}L>L$or$`a?yC(Qp4H^RhbIdY(Tx4r$4Gt|cW6B}GGnKqLZccJd3pvBUrb#G%T`U{i!)gh6`1A(;mAAKK>d|#cY$-dq0NQr3MP*l**8BJG|6Yuf'
    'CqYa*aw&KJw-iahBCcY5hntaDzyfcXsLV4udm^5|3uf=|3QB|nOQOQ!JIgif4q$_TqsMnB!VvCx$mmLGiLh$cc@M%Aw>%1c@@hyC0MPve10Sz|jZ1Tij{w{x'
    'G?#P!1w$}myZn<6NZ=TbmCnAjqcpr_FovJyM1rNZ`cn$l5ZJ*oSs}yM3A}k;)c^-({7dI+<?49&lpGxof6s1?(oN>+)jVC_{Tam{+#JSxb|`X-5Msp9`U3zO'
    'ok)qbtr7;6pw04%qBYtcqomT7lIg1D2nsWTDu$s6RVr1D24qUN%fc2zf|ZSu^EU5EW!o1xk3#9&T5hS*EV0WqwJ8QvUZyy&9zRn@Ihs1!)6_9tO<NwI60`&o'
    'JL0c$3MKz#9e9+~o>Z+<_hJN$uN#)kT&)fGe*p4ipN-``xaUr~ZJJvaeQb;lJncuVNXxeRJihi7`6fcJ3Qt}@r^F6za_sf|t-1yWJqd;PFSMo{fhV1exR}-^'
    'l2R=v@E5hvIt^$Zr!Z-;Q3qoA$b-afg2>a32@EbYa93Jz0VZ+X;HH7rN3=}bFGU6r9a3DjV+l*%&lUjnjAd9M7Q0|d2HX~+n;}`IW1wlI5B54Id}_5kfkno6'
    '&J@j#zRI4&7oG;UJJqx4?UcT7Q|HvgF$ar2-#9C;eV{hR4tMz)WK3L#ETSe7fV%FW0O&Sb<cTSP51nw=J8`V8CF4GFa&@z@ZzpZ<j?Om;185J_NzFLCd2-y>'
    '8xM|gD%?jMheDc#@k&upq>Y@ZtH}!;mc2XB_~QnIMoMVKbS|n@U{c7t7%5LgAamqfx|-dMy%O6CCc_(S=PA)nozBuQJO9{e>DeGB1`XxqSnDuK8N-o`C1CPG'
    'XMqchQsU}k=Zkk;?-3(Gqrd>$jtEhTbTX8vw!J?$Y%-vU#l|ATJU9X?3{J^VQ38ATmGPnZh~2M<V@2|!j0z)j$MrIgDD+y#DPJUIh2fIQxH%QKS(0$UsC`K{'
    'su?FvqBwUX&y0;O8#Tr0>!_vBXrqQ)1);8SNAg9ZoQ-ka5#2%d%f`K_^>dF&dJ&6bk1VuQ#;8nWLR&`5CQzV-?JSN5l`F|?ooEdddLgn_6my`N`YF_WDr%o>'
    '@nqH#w~LX{PGTaVi(qP0%(Mn`^MsgKU>YhK@7-Uq7t|o#{dqyDQhsxA^yMM^`IVT%Dn<n@rr!D!YuijAgWz=DN?JT-ysve=Aq*jm-iLEmU&7>&d1qgr70{R|'
    'ULp|_RcTnBt&vg4YXk}wd;vUW8Gi_o%E!Qg7y=WOVKCRbe`iPv{{Q&IDTMR;OW=n>R&W9N4^aIp1y%cQ4NGcj3B^r>x0Rlsj4RM)mAWF(sLTO^3o>Kp2#zC3'
    'BY+r(9Kd4w;%d2`%fhFl<CCT*K1%!V1;X#FGb#tt^Z#`rYc?<wKUvV42PYj9{{(mJuSQbRfXYl~0cZ=DK%wQ7x^q~3<Tb@<z5826ndA)Dcs?4XQ{_yZ@HUNN'
    'duP(d6vrPW$=?A(dV%U*b4=kPtZJd*kh@cauZZNnWhJdpgc27l+}_B65#>q7@Va9V>}jW}BntHIgiV4;o{R$Q$;|OAu&~(@K0nUMPXksJpV}P#D!dx>L<+LQ'
    '8+g9p27)86<&Vlv$+kx-lKnnK2MbQReN)?B%l*vTz2F$NIbyn<J4Ut~NG5HJ$*?kd)DWCYmmP%18~EPt6>C|6@Zs5tmvxUs`(iA8PMUNb+npEfzNnPhnLOY0'
    '!9L*3LEQ`7tOI?zJ;SJqfSPLiEQyPyYyK^JxT=r<m{Dpp3SxNj*^%4%6$vBRy6+yzh=#2wV4amI6<c4rfqr^U^f!fj05}<af1*7T(ypWC?Sw9=ct>>0ud@2?'
    'hn{;1@q{?|gn!TkN1+Xk0LD@doQbTdChm|DZZ-%pu-VXgETiJEQH*gf=ffSW{JIt09kyQ<)Hnc0!wjq+Y@6U?#`Q60O!u#WHQQ6)Zta%rA3r2iC$Ch`x|K<B'
    'c~uAM!iDnI%?2ME7jC1r6s4IM*9h2Bbh!lf6*dzy_Sno0Y9EH=wP%46))@1~)_6Z5rG`QBrEJuoyzYJwe3T?g>9#ckR4AjwSZ;OO5my=tky>dUt9=&=1Fv+r'
    'D|DpG`NvI_@g&7j#pN*qyZN>c;ZKY$8^ib*Jo!I2j{I2s=!k>fgVRtfROSYz>^k%YH_)R{`FYUcX2FP9Vw1ZHKbuw}QcRDU=+S3r;|6@86_0G}oH+GmQt&y-'
    ')3_9Tg|NjWEk%fdUGj|0^n`Nbg^+(B-)ZuL5d}3vEfPPo9bHmVqRZJe&0X+cBT2dLF-eHomk)t|LpBVK#1(UBLLq~G_GoeFv#Bm{N_2`D&WjWfO4!mEVb4Ja'
    'BtM=<>J_?>c3nVTOVEHLFN^$80b8Xt#1UcS34KOoU5bX!QH4<!4b7Mqg@pOp;3T@XI4$~u$Ui{j&$&q(=4y5qO4v;`ebJfcwfgP8bwwfB3N_MJ3t59Ix{MOh'
    'yM~Lk5fe|MGwf@%lj}>*jPdn`2}_ect1@C^1UlNBsXMj><{h`it1^e}9CM!WC{+7{*iX4jDzQxr#+ygZ1M+N^#2&2`7os=|@T&&!*_%dUtm14pRLj%h)K_F9'
    'j%3suG58y_rpLBh+q^}%qi?6x(IvTf7H9Grxa2zngVi;@EX9{*I7{vJx$6{AHX44`nn46;2AKN4QfilryFa2hpz5CrBe_5ikY8X=&~F(gwE=4RD!^1-mj}nk'
    'zdHKDdmv-l!n@_c@fTly`X#<IL?l^M%>fU~TC#*$OSaV101RZ8xPMhk-aiPVo6B40?%$l7<t<+thBqQyF9RA47NDV`^bC_6l@;dI(OX)H_VpNXLJU8Q=BnUF'
    'VU*P1?NaKsyUV1+l_Za&iX79o1B{8HpUkQVYrK6DHs-M|xEnDfG#9fcxeCkX0mO9V)(M0%8v=8;&da(&L3eO@fQJL>%FUO?3rvXId|i?^R{Q<gx~|Dbvg<_k'
    'c~ZAVho0m#o(I8Er=*K$1fYS+u*g$k*r;fIHo_-?E0Bx}3>UCkr*(qj2c$e;_o!>VGK0val?_#VV*?f6w8&VLYpASjfIc~<H|(Tim(B>qJ4-9?;ZfIIEyIh!'
    'm8Sp2ErITf>cS&ylg71K2HN;Su^4R`g^trs@dQe<e2YsP^=bK$q73ZH&*^1{D2mBXqf_Cu(hRZ;1Q}Z?b#-}}MD?;2-K4&34C32H|E>Kk#mASe<*P4S$tI$!'
    '5XQq@%R3%7x-NR@dL91hEPS+0VU!F~3(-i#*fl!**z6Z&%h>na>{=TPV3m%MK<^C*J<FnwPJv^pVh-<|2vY*%vLp#Y)^_$ZidryZ3F*<^M?_KRTy%<lI#1V?'
    'WPmWMO_Z0wbJaQ0@bLeVoR1QenF}0>oskcZlvEF!yOM!RvsfkBfFHeml<G1p{3GunBcJ_~?V>bR4^k^r>^zPtNu9NB0m0)T|KZ#ior^0^4Bol>V;Q4VzD`o-'
    'hDRbx49a-E#*2YQdaEu!TOG#E=vAlw%ktww*Rf<Crc)WF&<F?woX%H3oF1ex>LL__iDBGx;NmF$J2Bepq98v_=grf9Iz(e*R!3sm5RMj4&koyG$^=8~qIb<9'
    'J$nK~`!dH6WgNmh6(~E8=lNL%gam~H&FVwUgNH!{;?mACgtnGs!ztBYG-9!lMGm2%^K}B7B$hsX96Tm3MErmmU@vL$OXlVDL58aSM>Jy6?rS3(i7TqI)i{lG'
    'HE}at&A2mBg-pNInR`p;1Ht%(MpT)e(1sf#nCgTs>^g{pGe#@@*v4q088i$C>Eff=G+o-HTbsK6v~SA@TT<*-Y`d}Gtfe^1R~{^eMOE7+%j%=UZ;rFQ#M|BG'
    'WKJ=_h{A2oc9T1Gad@1CX42(#CB2O3bYU~vG0yN&I+=9G)9k3<?PbOZb`0mOu?f%x22++0T$~<HHo?yD<x)`8?q24ok0$#7Lm7?Bb$4sabm|h5Hyb_fYgFuJ'
    'n3vj~jIPh|)YOb$kYOL~s$5j@EHA5(Xx){3s}-p_IMv2|5_HW(0-FL?>k|Sm3l++^Barcr4Pz`vHL)^hV8n7p2D%*_!K9^LS8*T>MIj)9zRBvLqdS*Xr#t$F'
    '&}AYpDFX}c0DM3b!=FvDE^f5{TxI@8W}qR}vf6#|6?*%)duA9*aYJ%a1bL;Nr8&AZUvm;YOvHOF*p4-dhn=LZ<arocN)=2Z%n_w^`U-h7Cm6dsNmHP=Wcy=5'
    'Xi)DdV)QUI+7lHoLYO<oWs}G)y>{Rq4BAGK+BlLp1_}zDs#uo^2Ko^fu%%rYh%p16qY;qviH<YfwS6#|TwJblw-G@)LchPoI!%d(AC#_<l4J1ekputB^6#_o'
    '`zZfDg1_<iIP~x1mFEoiy<fXNwSU||>T)EsY(HkH+xMa92RJ8VgzhdXOu0xRV)QfvDm#QfNCd*?ZxjU0AQfXX>V()0WV{h2B%?PpAKLIMcb*stO$JgNd3@p-'
    '3W^Z+BAkbLiu#do*pzY@I9%>?XRiT=AUHM7A6o3;KQV?>V6aTo((^7MM=}hPgr;j~h)b~RJ5JDx3iHG(BBPw+qLqvlbQ~y-x@2KIjBc))m!#!%L3F3pPiNCI'
    'jFU*0+l)Nb-&1oU%i^cZm(adEa5)N=hS2c&66wrrP;f4LV+6ekLz;?XCapWB%h@5DH@|&1b8<y(el~WH4yb|~Oso?Y{6lUO*TvMhVO@3S?J^|jjbO^ui*2%&'
    '_3A4y<rR_mom90gdO<#n^D<6>qDhmiJFS(vJMq?OMN`GM4}vd8YM$s8y`BNG`<HjoK47?aL-^PG#k*>s$W*!HnI@i%o87kFsRBv-V+zUmyWn(i<zI_fT|W6D'
    'EGps6Em7>h0Mkf)UHRm6J!z#E#Eq2UMv^hs$i684jwHBE2DUX}RiK#$%xJJ9Xxk^wH&0}eGmJ!sK2**urX*xEAHbOhGBT=2Jah;h$0A2<4IDhOo}s$5I-<^z'
    '&gna5YBfOKRlgXp7V~>zPD2lU-Ss*!oJO=`Pm@Uidk0!+t-pwq?G6ulPeo;T**2@dnKTL($-HjJ0_m7wUv3j^DY9KJlghHKYxQD1Hp91so4T4os%O5W)D<D0'
    'VK}f^UJeo;nEb+6!}me5kFOeeQ;!}5?;qfu%Li0gzr)Yd_Y>oMDyw(}aZyGc04niby6Mw!?Z$ewj!G2TF0Q~oGs=zL?+4aQ1X_E~*}1eJrazqvVms0?t+PH<'
    '*2*<26oUorE4mB9uFzmcEO>n(j5*SRNkuhxbG1J}6a)XB{{3J7$KU_;|2&xByCDW(s2L4>4}acl3&7Aa+TepWCGU!9l9AIe%HW=JlqQaWqFi>Q4{?3>XChr#'
    'FPB#%=cc|o9sTNPBDF5#mWUD;-Hhm<G2$2_JCQV1em?QA0R;akR>KJQW4c(>W0ME~aNaY}o!pQ=64`CeJEU=7A2@9Xo`p-$`4XU`vLXOn@BV~52AQgfm{`J#'
    '#fVYXr0xWRhnq~8suF8$Zys?y>?5r9VK2c2Rqelf_YN<pN3S1!_3SYc-p~fSnE4&CK>8*ImCRjY%}Zz=*DK+&1H*7`^n%}_1$Bk?&g{!h#(jUz)?ueIQj87>'
    'b~J*84bl&798@zDg*CRWzzs-&;|NvSz_7W`J77ORkoq_nnL4_6P<+u%g~L@%L1tgv{S647Tzg?5NN%uAROUjBmd;Y;nASbpM|{1)<Q@8?Y#R?yL4bS^WNVD0'
    ')3=D380n4K_APp=7%RvlZw?vrUr|J~u5jZ<@->oTw`1G_JIk3+IchkCqa8M~hXPe@UKp;2HrRqH>^`<*43U;lw3P1j;3{*fO6l6nr79X|W+SARW*YF?$^*^='
    ')?uIQaeHGq?5gh00*=>qQBb_o0bIDg17K=q6Iig8Fz(Gb&9ZMRD*&|R34LQ+?ifP1B@#FDGSj#$3aBAkrvhDUs?`@@ma}X{rW|6{?)y3Oa=40@sD6$DR<M)E'
    '7;hCybPw01P^GzKAXr+AqH4DtgH?XH7jWynM@W@yoSKkqm)Z2~MisJRLvzcwov6+lnt)u(jJi35W(?Hs(by)q&EC;%3FS!|)Y?)sT+||qRwsm|>8T0guB%o-'
    'S@zWezx)8V_ZLTQKaQ6pv*&90$zZg8g0^h4Z5H#zku&(zDe7(un4M>^WtF56Z2uY=<KDbR?*oHqKki$PgJW;3140c1XYYG`<p+`}@mqX`wWLI-)A@a`(yS||'
    '{=TKk%VHVgKhw)H2PjBAVgm-+{FYMilH50<#}*ZY_l|JJL-Lasvx9D^;*m+<BcmYg5KJolT=5`n0v#vKQX~OG2`TORYju(I-?$>NV`LJ7Mt-rIWd9h$#h>4D'
    'SUW`nl28Pl<GG*qL<JGp7>5~WxH%NE<UtK!*AM^%&MHjEx)=S(<Uls{k18@LC)#ijw0mi1<X>SqEVcbGn33>un<cC<Xc5O4MX6jR8F|U-@VykiHr7<NHRhg^'
    '-L_e6mKw7DeZV3w`s=gQ3;*~wH%Y9c`NoqepPykE3t==;VM=Bd+--&)(qWmzm0%f3cw%O3URPQjA)1rL_=MC#IT0Gc@WK^RQZR`NERmC5AB_w+)*B_i9I6OA'
    'Oc)+eeq0@Ou0pWGu|>;!GH4MAEGcO&8qj0PQm!h3<48_21ZuiQx!}j}#loWIh~$T5T}{&*)`5hJu=eI-8D0j4x>D)Fi|vYVIlDL5MR#OY)%B^?jz>UW23lKA'
    '86!NON4!xfF8h0mx@2P>&9=FzO)Yhe764(ZaL3%vK6x&gAB>Z$kSeZKutkI>gbssW2k)xy{};G2p-bNm^N8S|C6PZssIVI*vqlCedjq6X{4}W7W6uNt3pCIO'
    'WU~&TZOo=t-PY%gU3rS#!D6~5I&$5PRkR`XQ+LqiJ4afJDSNWoy$|W-;Ftv^$i;0ab)ril02^iSE<Eu%M7Lk%^|Co>y6_C_fDWpavszcRPMS?fp`$&-5-Pg`'
    'Uuh{LD)@<tOWK~46ADEE2{4qDwLVG!>kRk0)7RB;K$CnB7{FpKB#RyfdfI#4Dfp&14Q?U`Oi;=;f=z9ZjLbYUozgfsBd5BN5lL6xc-@Whcqp_4N1zcF8^-XU'
    'jeYv2HbK{XMG;)x;|{yVzD>$<9G&xx6LA=@BHuSPQbGH(1vZxE+0wv9(D%g7LG%gTIjis*F8KtO7HD0#$Z;cRb2@mLk7c46xIAH_2sJy_r7X<yx+^g`7|JY$'
    '>S8IR3y$f|*Ngy$!D;#8Q*m?$MFSbFEL13B-2QrWe{lLQ_b2<_{qJ?aTUcUl(?*2Se!P9I8R&-O6M?D)okFhZVsygJOrEGiq$b)yZkyy@cSzfX+l*#w1eaBj'
    'Y*B<u-Q0F*lywwt9*U+`<fiJ4?p?1dxcpOQO`1EA|DE*ZtmW!JYZ`m*BXZO#LVPjR4T!!aT*Ry?9<72)lj;m-Wtg4CElGI3R+2K&eC|-_j6ArJbB30^K9HIg'
    'Ts%?Z-q=3THo=Wk<q0(??&eg(bWY4H9KGIIE2h-&wYKtPSR^(Qb{kj$K6zcyLS2zkK$yag43Fg46gMi_Ek<q)nFpwvaYTh5Wixmv_SN8IRQMy-nMswSI}!&{'
    'Fw7Il0k%ufdn$ooR{@2L^K2yTc*LB6iU4GW7Rgi)$`UWaf}+%jh`lJI78x53b<zb&k0R3^j2+Ziv3sUiKuo5HCf<^{;w&n@3>yX2Mc7Zl>EOEtBsBzE2{I^_'
    '5Lw!GDNj&ns_mg=_DN0+2JMGc%;sU`=VKghIKNgnUS}bpN0`)gh3OHOc>1EDv>pa<ps|#Z!gf#F;@!9c1{^gt$K(o9W8=$j)w*bZJB!5ca0XOO_b1pB`K9^E'
    'Jfxh-PV>zpm$lr`0Brcs{D69IYFCsnik?OEQI@efIEy5Q8F$vyU#&J=TH}I*{yElI0rAG&<FA@bPQ_ap;m}fVw&mpFGQx6g+4-og!042Y6Zsz)QgLRktQ-7-'
    '#4%9Z$B$ih+W5Z9RJ(D>pU2mMj3PPLRy}4S<P7x?a0KFk`{L{0K5_jELruvk!-h#k`5A>yo1Rl3nVNw)QAonEBxzepX*fMl>^vRr9(pigpp*cl9Ka_lDh!#&'
    '!^;gqdsDD(IytE0+8yjmWTN7i0x@V82$X(CVHt7cuz+l_^)W9$AIWsT7)OAbM^T6NbXdWGJXpZ#F{B>A5g@fEyzQaTS)8xpy1W)H4|aC(LmJ?rN-)d1q-&9f'
    'OS!yY`m^+UNOALkrc36BX!mnKVCB;!=0+G1QKw9Wh&Q6|z!)))(wQ$^j}Osj(UjHT!t127w4^fg%(aos%refL#R!oKj!{+vDIFH*q#s8_3?`M%|Agi*M8H(L'
    'c}$F3CR$tLDqj|Xd$X+TVsv;|!OmEP)eu0LU9D19#KB{Eb||c0R_Wo%(a{%&=x_mJp2tLAKH-nI?nal4F}hNt4GMeGvm8wd*Kkw2^vd;bZara7W_`ss;v-=;'
    '`>QEzqf%`T5cKl!QS%h=;o0O1(xtEJaRX5&O$Mu?xFU$8ILj&^tE$%MP)b0Uq-{BYDS4kX*_S0m>oRD^F(UGkOd8Spzzkd>6E_CN8CDwwmgI@}F0`VrO7TKH'
    'yJB#v_U1|B6p@P(FzZ*mIyxh?s!KXuiwBcxT{H{DlMZxRLs2>z>l<kd)1>a3YTTBDsZv)Iu8O*|_>K}|7wMV_pEcq%$g2yPG<9z^b-DwWzKq;`;B%V#T^#Es'
    '^=`8%W2syj39a(f-V|e1PAmvb+@}Na0X4*Mw={U*yiCrL%-^UY{s+~=8&$(NqD`7%{O<E0_d0aLzB&imVJZ#Jj5+_;&v(@AM|SKgwOL2Zo#tfq7Nip<?&tzd'
    'FXPr>@kw|S$g?ySMlL}9VsT(Y;IGeHlOCW9U=LJ>x+8`vgNdJRn|5Q=`iR>^W+tov<xEWeRQS5l0Nk-oNG?yh5y`0yRkEu!7XV$rTT!oYF{jOS^g2exA}bVo'
    'NYyJcn2P`HADy|8C^W%W7;XM5q1`5*@6D!(rd4RsW0u$*9Hl)Aigb^9Q|SxaGj8;P@uz`#@U`Y1*L~kL!#;Uqq<^X{HAJi@Yw6Z?uC_1lnReVLv^~M9A2ZQV'
    'Qf4?=tUV>n*f(EPJMd=RFaytu(jc0U3Ow5PWMK$xao*_gvVF{tWH<cJuAvy(6BH(L%4(r`(v1l!SJK4K`Yhnd#<#~<d3*4<ey2P3&(uo(#8+k7%#5uSZ<!6K'
    'UMK>CyVv2`Dcmc%EXQAxcv*@HwBt0<)??N(I5NDnbEq7r;3xT`ptOJ;vtrEg5g`+zoTS?71mU&U<Fd=x((voZO!>0y)X^4Qa-ccWm9fi(F|*wz#p=yn?{suB'
    'nRE$(IVc?>PWrX8OCP&!?d(}+IKwa?-LAp>w0<`oTgG-{>KaM!u9ipVo^T%NZ^k-B8`1mbMiOOEGTP`;a9QlTz+*1+^2fLokn={Xy(B{f+9*j8I+XW=w;2QU'
    'tb&}Ekn3_8DfZF`E$H(W!H&oCGT3m)GTWF{Y$H=<W+0Z*GQ=&>$D8C;6tA~5&9bFiqEhG#C}Z;XFY-F{2EQIv-ml+PzZi8mh{$P*A(%%!YlMA7{WhvE2Q2i1'
    'URmlygVuHpX@{$l@I-okVFon8TZ`S5@S4g~!ZUf=zNGrRnJj3wqj7QD79p!Wo&fAe{;_|eAs~E5fT_U?7fbCQx10+!Z1nk{G<sI_AF-@WY%uEIcN-RWwE5V#'
    '4s#b-iRXv`ChQ~nRu*L{#z5(DukX?#k&7@LMz!fORtQ#dz(W;igYjoWUS#>`iUBIpOElrTFGxm-j;BvB)`*O5808o^AeWE)pvPX6d1dU&4jv-2jXCiPBX}U-'
    'b8#|>(NzQBM>Pz7v<AZ{ABa_hd}n{hUEn`(&mtZ-iMAIUBa1X8uGc%Y&JAL^=_8@F$qi8^AA2JNo`U+oVHah5AS8z(eu}dUFUV;e1IEL`nsHOgbt*$;u~PrY'
    '$cSsmQmv35r4%M5o5rZ_V08Kl<Y_&2Td42&U1j1q&-0J$0JCguaMYo>Q-~cUw^NkdS~^Ad8K*`zQm85IRoj9SW1UK`Az|TYsuh`TQ5hf*)x|`bRM6_(4+7|k'
    '6^n75B{ln>mT}5bz-1ylQst?fswC)D%UKI0lXJGbBS~VXF{lLcy+Gh88JtYiMmL;M%Y5m5AU<Pwcy8kTL?f{=4IP(`f55lIV!US6AUSyN1p%6L8go0v07!}d'
    '-kStp9BqgSigtZ9Y(GFxh>r~i3>+#fCrRfm^d)lL#Y%Y3=B^IvV&|xgO=U=-Mo+W2zGNkkqqR?F>?5?#sw-`_h(;Y0p%%$?3`PrE1OuMyJooJkXGAoj5^x|P'
    'uz&1h_$mC^;ftCD>?(MU@mq@^v&C{4u|Fs@XJ6^?+30PtyE{bIbb{=N*Gz(W^zu9{iiskbDLNftRil636r8FE8b#rCn*tD{E7vVRJdLD-3gXNXAdE=%@JNcK'
    'IbNPL-<M|oUXNu$i-=I2wWXzI&^%FU)Nu+)pnC3gnF8Vj&V_|}v)V4Zz}qF5gF<SC@?c8w^e^H}1`AdO(%K+GCt4~fgSf;_R28GDQ3Qy}v`IFN{EclMV+vs4'
    '*;+nkjFrk}ii@=A8IR<U#zjO4%e#&bo8m^i5#bjz#~z@)9cXTD=ipfAN1N6?4fF*CJ6+KE%e|m%ATfL^@fV3dVz@sd7@Bk~@P*kB=UXD8)o0;~8ElPhMBxyS'
    '%70N$DP5pDN?=oPs7?Lm#OES7ETAC;QkTW7xBJKNUXElcB&KR)E)R{(Jl551gJxPc1YtD3Q&+paxs!m4*_qmLZnCfvBk>O-f<3F!q_%*HH!pLxB4P`u7Bebf'
    'h>{p_!t}n>hpp{|qYq72akS@$Q)$`p|NVdeKj7aJj6|%=Q~*975;Bysj)qLKO2-~4in<-3T_40QODekmddIACPZ++T8^(J>U?miKUoYEz&yGCH={Zz#a^Yyy'
    '?aA6@+O+{ObvqAj8Zj^HtwB!d<W(IgMq^PT{s@8cFYW1naBQN}(4Ph3bl_Q<jPWe_bauo&%kM23hPIgymQd7g^TntudTk<w&4gAM2kjqQFFWfArjsxk47F`&'
    'p7h-+2#)>Zp06W?m%cdi<-QU}Xv+!e+@GQ`7Nnc2tJ=hAOckw0!f^`z+S_s`G}L7v;X&5~-mX2!UWw(Xv|!L0iy<Ioz7zRI)os*rA>TS->DYoZl~xy1VP}D+'
    '4c(grx377hDC8V8u9=B_5cw`7Id@xHW_}C;<7xlcQ=1OS-3rjw0o$@^YL_i#fLhMtOCZbOsG|HeCc1lt9!m|6PfN-mMJ=A5$c^UcM#m?x`^4jkJNi;Ted>-r'
    'Ke{~)8}pofOzWQ>S*@R(Sj``Q0qxHk`3F=xFfuFX84KW-AsIAkmP1(sWyA--evV6NO>;eTzD0-c8M+@Jeag{9IhD3=v<~}E?ht7Psf>kiF-1;BpSc<~cRbW~'
    'K8h?;(P<(K(-mu0L(m$hjbM6<+KfZQg_Jk9(9jY#Y?IP>;UbFM-T)Qzl~b+Pp^RO#R0&V<#i`KaPLzMDvXkSI-l$DdSqG4dAp#IeQZj+n3d630r(w~Ym9+mO'
    'K)~t2pH!xeiAmqe@+K;b;U`?ZOe&9&02GFRkdqCL#>Pvbyq@d_?%1&BB73tEO_cJ?-OxD?Z(HxjUA-TFZ13zV6W}##EM0TS_F8yTFCE_NdATBav}i3*`Mz1~'
    'EUqWBF=gP)HeT+?J&O(`nQ<T%``~zZM9LvHz*E!*pBKETiPdYQI_0Pk?udLIy8`4~ok~J^q8V99z<QqV=JWZwBzF#IMt*3flT~sjLTHkjr-%JxJ{*WK6pP-M'
    'ko9+HriTsrN+^Zac}j<+&w#dJ?80B^^;qf`E3puy{08)Og~p6BB0XhiODl{&d=`rU?mk>G+8B~88I{=rtMvqabMo1HfM+XXE6F*h^>vZcxUPRf>&-X3e$JP}'
    'W8W~;q#nh*6<}Vz{KM~_vn!VfO)tVz8|Ig6?A@^DCIM<Q5(wIUSMv}su`L_-g@{js%&^fUOt_jQXKRXZ3D-ePfMZgnjBy59vPIh<G~$VEF(dy`X^MV?8Kz|#'
    'DJkO(k@NnuZTztAG>Kq*|G9RJ6U(yF7znAn+4tRei&D}K1I1lTK+~oTsKhB-B!JS`D{YyIrd!M=&ttg1&Ctn0S@E-*rDNx;fSE!Umht80$T>{|&Rxwl9ojj<'
    '#Gii|7MvIXH$p<eq`%PG9ep9uRX~M+HCOt9;T|VUKB1Ym)n_ey5v1W~ZTKrF1)a3#gpZR}b`8CC+d@SiDPhntnQZk~jn?S#U>J^KM`M_V4hDn;2s}f~OowsK'
    'aevTzpLU9}9A&=<p)Q+v{U)e29nq#0sy)JbOU$7ijZ&MN7_o!UE5a<vTSI6V`)yTQXVS3WEQ(&^&D4<IOViDr<o4||N`|WPAfI>Jsp`)kXQm3QkY%MRN+S_p'
    'v=s%-DYXnCO@QcAEiD1eBR!Q1F~$E2tb;$kXj%gH+9QbZqE_L8V0^I!#BGg1Gse@;p$KhhVI)XU>vFV%O0<;#l%2vi=3>*5JEqHi0wt*-z{56C4N9~NC#OTj'
    '=;537ii34qj*P-Fx-!%<NO??!w;eG2nbg^zMKjjcYt=fwAP+F1TaWTuSQ5~qeBhc?@K%Hd&Uos;@?bWiD$vpfxX=^S_2Q2l<9Ai-RY>F3u5{WtRQu)eciamy'
    'qbPnuy9@p&WG`o)FBLYQ<nJUjUF(!bo!|7&Yr5qrhq$K49FIz+GKD8;2Z`?^{(&`gRBM!pL8o)P#<kf?C^$tLOJ0j%!OX=k5%`(E(vP#q3e1EjK88JkAzTxs'
    'C^3{HJ`&bdpPobu7foe}wi4%gyCXZ0YclapQ4TfPsQ%bZi$O`XV1!%MBvk6hC_gsK*_&KcL(cw6t1Co6A}wCms=XpCV$$T92_%K<v84r|@O>CsjpCyacP_4w'
    'rm{=j4mT1E*Y1dF342NwN@%lv(Tq}6ZBtU=P>?k}1BQZ{GQ-j~kUf3g+4|YW@E;Z6`(9UoZ~0NF$D^85<MVY@=c_+p?%jrkV@J3{J|k_}v&#vN418_53T%<D'
    '8}WOywmIC@NV0LKLMK6yYg?`KQ%dGlZFG>v7lFRi8U}nVLgMH_0IxA(c}IYAw)Igr1`*trt>mvq@1p&8)xP&@D#p(D6$O!{AV4DAa5JZknz+0Ix~IPRay2lU'
    'y=Z#1q~O>*w>_GI2O=_w8X6_PnzG?m|M)a?jH>#j^3LdOfX!w*{TLmofa`IB?6L&@N1~ATtdYLUdMBZsfO;3D#}}x3HORWd)J(L<2TvP$(1{>m^ji<p=iX5D'
    '#?q;dNX_3nVS`wgR-<MkQdHO1K*okr6bjCD1V4XjhT$^ub}4@Xo$<+=?4NdI<m#%V6MA_QTip;3t2it<IMED_?Aw=*zkl`Uo2RdzeoYba%~1-IXJd-tMRFGE'
    'U>!X({ls}{nY@a$b8Ho=oU=&{lW-*8l@z~@ov@rGb%~A}m~I3qzO1f{rcwEWI}fGkaCbyP1W5rfuANyt$DGF4=(UswijK7+C%?=B+CS(?(aOV%!j3=<veZUL'
    'Cc%s!&Uds#?WC4HV=u#anx;v;CrT+qDS)_rF>T$n3)D4|l&=Ff)K{~s$B1*X4zB`p-%M{l^=}c&dtFHu=yEt6dXw)@|NgIk`uqR&AAkS1|99e1G76}%>nwpx'
    'Nhr#qvXvzbFf63lc^#8wver<~y`OhFg}t8}cla!c62V0p=6?9r_1d1AZ7#b*u3&TOqAjz8M>conBE6qmfn>4D2CvW&%~aC49GBOKJWLdgr2SBBY9V4Pe{jnz'
    '^!+@5u^=*{_{rnVJt+XIeoQ?Sv=#7sO9Lh6Oa4IEiLkN4+8mXcsME4$wud+)j2bpu6aRyjbnDe`!)lojKemLr`Uy~oeyHKHd1BTD6#X`wDMyTMpnT#ysznt`'
    'qmZB}Ulb!GP~Pu6R!Rl(wmLx4>kz}xkOF!MY}DLT>wh9`R_1^uD!F?kHY?+3Jx4Qv9Ia#%3d@O_yTt-Y3A7)-ObS*68a@D&X6Jll?d}9Yc5Yx7^#6kKq4y?&'
    'iw8(iYsFj4xLD~={OH{p=ZX~P*wY0!>yuj243A5qACkW7ZGPL*oGa!6N_twqDLNQ(u}1nM(r5Rou{q&*oDD=9-os<%l5lY^IBHdBWqEGxZ-NW^oF=r?z^w_>'
    '0as|ET>q&5NQrwy)S(+BO$SI-x0Ud_bq}45CB1OI?~dI4i__zYxfBwDVl`L{EQO6&U!Kd2hyUCkT===i=#WT>X1m^aw-LiuQETnp`nj*nql^Jy4L{9$Ja%1n'
    'S{tK_gkNqf^?IGkk^%mq*`vFnYxOlHs0VUj_=-LHQ9s*~S`JP=J0gk+TV;o2SIaZKJv)A#B~y@%a)(x?ZuRy7YzMqOakvW8Qzyu;ho~`e!}@s~qJNPLT5lj%'
    'YglYVu4WjV{PGJ6<?e0R?o>~~^M=7b(ybXF9$}}qx=e0;%k>xN-~7a*yp>{%Hth7pK!R^=8K4YRwWlpjp#y_=*ES1uHz9$#*FlsB*_jfzFs-!~7U3%1V4rNs'
    'FgxHbEgeRo$I{}$i!K<n3|N_Gard#bk_b)qUCWTQLtF*rrQz!J{mE@WFKDsvPwtggRs#GYg+}5d-uRf51V8cZe}8h@ZFJk7i3uGM%G9z){wbt!jp=O&pT8l0'
    '(`NIOru7VT2HTuP@=9LMe$-hGjLrJW5bKYHTpu&BCuWpC-;sg#R?htHhjg8W6ir-aiL4IGJPM1u9{^WD5n<exgd#W==7$X3hJ}kV+c6;6wA|Ujj7CXh+NzyK'
    'ha7kj8^>!|K}=skBatvhy_m?mL4D!JiFL=SkH))6t8ZyMOlC(FnS~7GTYZc57#G>bG$N*>B6l|#(^N5~rcvqOwcU(m^P((dq+Oy6%+6*qhhiOpq>PaigG=bs'
    ';V+3%_EcoUpCL3?GXF76qAUpjv^Boh#zgK=Eyg2wGanTiK~rfC)~?MR3K@1#h)~dp4<7;w@2ecOlxu#UZH*;{o-dO$VtZk-$BhQNndjJoYHFo78zluNCz)Wt'
    '1$*NOw1ly$rX{kYru4UlaRGzpl)9P(s=$AVZ4k;*Is%{d*avMj587rO)C_oLB$Kj~-$fA=O@F_lGX4FOZOblZ131f~YK365HCSBF0F0_mGEp>tX++etqH4BH'
    'SQ-{AO#_xuSMH>Cyv@prw#m7)r1eR|M#O4`LsI^P5h-;XAek6Ko>97bPv!pgf1!>ljn?yvV$y=nRlkhe$_a5LLi3moaCEW;lv=?<iMtFD6c0lZ40u~&^<XJ<'
    '7#!e_%0HI|F-?uDp-!Wc(u72o7Z681X2SMSoAOO+l-9tYHl`x2nPfPO=peooc|>FlBwRS>b^zUz{s8^zJ49~*XEvrL0h{od$~e&kPr%zhHbN`j7+0`6%6zUg'
    'P2lb>O4fN`>I+r|_YfXz^Q6iP3#g4X3d-w&e|^%aAQywHJ?GUXC481wbutIK;B<0psmBv-mmk~t*OIDQ#{<;!`zyF&!?W10aF-_ab)ab3rttIB>P;mg!d6sn'
    'OMGa>d>2Hr?7^pg7cM8|aL#}rMjf<slVS3p`1C#k=Kcg1^**K%!sOuhZ#|%t#aLU^JD^9tmkF@*COYa6cbb}7yLMp-It!B<wu{L|>B_}@%xxNbR65qvwiMZ1'
    '%m6o@x8L<y?rKja#8idaTU!><;hP$$g%;YSODUQ6BwHhgfxG{JF_nCU`(&_P6DLrwG0_{wg*RRBY$hcfb13aO2GA<W|B-%@JLIrm_HA8vo%R%MbhzV;!YBqt'
    'BZ@_K(yB4w&OyDOvxx>DPfXH>*wnli#&8I<!HJeEPlESzTRx7dTUk2XIz`NWVT`|4ObGxn{K2zJVaqK8DwG3d0{Ed3y4-C~#O%cIRxQfAzW`Tf_s|il-Ib?V'
    '?9{1D6jx1&)rccIuY=(`IcL~mh3Bs48;`FUdh}%)uhuX&tS8^S7VoH;rjw3&2&sVD8jao17%%Jz+LgpSvRwZ8A@#=FK^oMf7yKAnt~hrs+B5;1sshIk8%BiI'
    'f<_$Ph<ty{@wTz~I4U_{A9?C1XR41jK>QKM0q1=8Co+2g-VJ7l$<YK?4^IVL?a2Kn)o_EZyKR<XORNV`>PID9w_6q^%d-!0nOnmWqY@^B**Xn7cmB{;Lq%=F'
    '*QgzpGfM9TQMqkYVRgMC@x;6jUg-L<y88i(gq3O8sPp)-y_7Y|EHaS_X*)3bGw?Zq<bA}2GL9DulPqCn%F`>>aN<GXH&ZgLuEl{N$pL(j#2y(0FBV&NRcjl|'
    'xTZv1oEtG-8!9hb)77P^F;qD)6V`Z$YD5^TF3e&aMg-8TNP}wBg_qcwcqhy8c+7%I@6DHop-*Dl2dz%_S;y(Ss{{|!Gg1On6o3iVIX2GPz%AqXI!6~zirCJ}'
    'tddqVIp8!<v^3^6mcWAF@)lue9(mq4DI0|eqDD~xaV)!NHf+HC$QvW%8wHfw?8s|gKdkeZN-sc;G~tetR4(!;DSbmp;*J)nZg7M@Zd>l?aKtcN6uPwHUo6x-'
    'aJHc)jKDf^0?vGbC?-iwX0M!>#XNg?WrYRcWFNz}Fal1Od2bA)%&UbT<OjtZ^0xS0Si+2}hAO;ci&U{nowLGpG+9Lg>2!(NTw3OLDTZyDtG@6B9PZ-GdRv^m'
    '`2cUBxyEZ4RC}h_Mr&3SIS0R}EPv}2TLqY8B^K!1_wZqzwT6$R*_jDd7@_&7HX*zh2+4QP)?}RqTk#$%k<2NztqnQ`Qvd~%0MUaGj)4iuk`IUKI5viOnMCzc'
    'pN8U0jpNew4mt-&2cYL0ABm=AU~S=PiJ|9LbiZpGxht1_nHuRiMQGmU!Bhr$Q<{T1q4Y%PpYc9_W$Zt{YQ(O3k>goGq8gKA!g4LID>Nr_(DIyIAc^M|{^l&l'
    'CH6T!W0@}>&T81o1BUU5QXg;wpaVSL-h(6iz~jF(wu2-+NJ^nGoL@aa`^+B13d;xwyt?~q+@R1~$ThqOlN3$VgMrbB_lqw+{k#cCRn!8NdaI~g`r1R&%A<Al'
    'P}OT9v{pAjsl^e|TPffH<ZWdJ=Mdc;IJpuLbU<Vx$s-D3TBA(FU<uPX5I<2U0uD&hUF1s|x=JtIasq1H`O>O@b|jDoxFgRwc$TEv#Px{ALdb58cB3U}7h)t{'
    '&AChBEsU7&OUHCh0Urp3e4CEmWP$A~gBD?s{Uaz|!_t?u7lLj(6!%PHuTkuqD#qmiLepkv<*1eV%+kdOIg8(PAjb#K@Isdwl(sTUYU939>M^}*+PvA=$Zw^S'
    'XJKMy=*G%u<-EW-u5hnu3f0iOHJz~~Kv|Dek^89cu)e6NC3=N1Vqn3APDSa54#PRAY%tkzeeHznD5-~tlU_c4P0>W8IiM4!!WfsccuH;2x37L`ZPDwU8q624'
    'k>e*q6U41ru~$TEyA7`h=jY*ByrG$AkAFTDmX1OeR&Xw-jAC&F6f542ycS-bj=r1(!OVSk_2sW#z4+!``7V2RbsWAEvDc7Fz-kYJlh4@k45}QTjE=vcTF-v-'
    '<h48MioVQtxx;ma&=|N6pFQK`n#W&^PCjc``Qj)}#3&YvcURGuO$UnL#J=T8u$SzA_8^c09Cb$ZhL$nZ<;mxt_bM2S_8!Q_)J!oLDOOH;5?Lk>^#C??z>y{c'
    'ZgSk$8kgee#aGd<eE1W3qqa+KSMj4`EdHhc3yy>ZzmMoem;BqD!2Zd@oo0|BaWh<$`D!}5u4CFvB1#rARA;W&8Bg-T2}fGWcI%}%t2s_$j#HbT;Ga+N&*%8('
    '3;gp-{DW|shxliPe<J)7<DZ2{asM#*Wp}(ut<q>sY#-PBmvU-;XOT~#$mjjD-w!(7YPBgxAV?44JxaNQKP1Hh_Tun=ONy`IU*W|cR?Y`g6O&e^)(K-|5gwT0'
    '7YiE<@eT3GABHH9B{^~{t`#;Xv=YxEjIpdEXgz&P^G2)G>}>D>+6$w>=H5I{r2=@h@4hzhpJ}GabSTAcjmusgkYaH}K}#R>?JKPh!rxMI-o4=gdx~flx;5$!'
    'u(6b<cSZ5UdfhG3A~ugQ>Xuad%;vmOIwo6mh;ea<>JEyslXxSg9wtE+p|5Ur72z?)dP~FPyP;t=(#eb2c280_%-myP@pa^AAoW)0=TIuweU%}(KUS%<|I#E|'
    'EtC4XU3wq_>+OgfDoR1PKphN0Lzz&~V*+TPVV4n?h^B#SMuCiX2%sv5h11U)=32dDvy>r7J+AKlmexs;!bwe5AxZ%(_sTMdZlUyFiHN6hkNb9MfTPDa%d<2o'
    '@WJ$acmzCiiYIAIY-oF@X?7I)?5JIp^Vb;R!W&aqHzYSYN?k3``nGipp~=pTiXRLX<6Z!Nn>+@I5mET&vca$FzMbene&G#Q=2%rW`?D=6g{i9JL+FnAmCgl3'
    'np$TJ-n^E84Kacri(qio=*MeVqt%Seu*uE<-tQ3SK_uNSMd$|it;qQ-GKQ8NK_D7se}`_}2tyPpV>l=2=U|5wBMD1@oBImy9tzchKL$L4Vaf;IJrs#!_^lbB'
    '?@(F*>qf{HoNf)*=Nb((1Vm~Tv<X&m-_V#mqd%G-y|sF#Ye`^6`r5qs`hZ(rkLFkY{JKMc<J+&U-L{`7ak4hkYH+if#f6LMDu7OoIx#RnfOBVN1N`j?0SZ3T'
    '*zm>Aw)xHd4HGW!{+v}Y@XL%%8vHT}7s(j(BCd0I>uo*;g34)Ll%F_{Qi{oyT*2lo(F;}v4m<vDPMxQ5$>~cY&e=t=YJu5|ibN+)3R76imaq!L&CjoXfnYp6'
    'o*WM5*Zlivf^lFU9u1F<KjOMVQ9#Y$+!==P6)?dl_kkM~HZ012=vr8bSTMjm4;~)>H*eUPz*{hSm9QcOyosG_QPoKN(9#3o+z$WytEb;cNs+M4HSWz^dR@e5'
    'hqw~lH;)#c@BV~*c?k6qGQ3^T;i1YXcNHtGg$Bgi3n2ka9BI}79aDi6qabn9RakKN1|eUd*cVf+?nau>irPj(4Dw_b?Ky#Lc~963h__-#%W?zpuSndE@*(9{'
    '$I-ZL`xA!@P#kIb!i;po*oj+_HZC`=tn7|-Gn@cs#I3oaId`PmHLQ1TrTM4;jQoKIToCfY%Uq3|@tS->8c_b0>FuW+h{`mt5~f%rghGtR-7;OQ>hH{F%)%)6'
    'FvLvrACSZ|`3?Bg9Ysc*9>;|$(|I|EpKxTtbQwC2Uq5DvmI{J>1I^qkZ=nqQFznQT6R0rEMl?l?j;f;??gCH11?~R=z{bLh8o)@l&O*gXcYv_gL~)3x#8-Q='
    'Z8Gmg0dPxpGErt}WOGG-h4CmeC{;VB20Gvo=FgpcR-(i4-CxkkB8r{IZ>MjTk#9QU5h@5#w9CTD%oNI*nIfuX7{ycO6OSyeiSrw&p(!uwY8kn0)=9;BlBSJS'
    'kCCC#p^2(dm8QRJS#&HZLX%e%bQAd!*Z?<16SvOg2!={X=n`XqSYUG*=%#<;lQo)YgiJjnSao<O1RtD%Rqjx98vJNQFo|MAiaxZUnD_#aI;KY(q-06zJI5W7'
    'pwF`81F-HwpH0~>j1(8x^unRHCWZ2?2m@!<fzq#Dy`H{)^y0U6(gC>s&f(C?kEd6LYlj{|J5d2vbM6I>@F$?>9oRFipw)I+QyKbm3P%N%c(9fL6X%ng1TH*$'
    'w^Fx6l3m>W5$}|db93K!?laM+2kLct-9)^&HKOcu;Uh@fgkwsyEk}(8O>1nbBfKfkfygyNfVCi``}{|tqFO@2Km*3!gIp#GD+@4s5Z!<g#;B>8R?&=W)@I`$'
    'ZYOFSS9L2Bu1(VmaYi#dna0^dbXC%sTCc<@yBy((Xdls+v=dm=eG!r>B?Gbz@ZVcZ<@r@u0o4%-G+ALbB-SD+y&ox*!WqggQ6bYhs+b0}+;&<iZ77~s4z|`j'
    'wIXg~_kk51be`Es@8Qp=flNjCpmo5fw_iQ)J=4Ld{(72CbQ4<+b>mEXJFGSZ^)h#^IL4jQP=q$akhU?2HRKWBezcw4&UW^Z=NfkPKXQIMKwz9%d%p6Z=7Y-H'
    'a8w;T`$WS7h*PSL3~z}fjo^l7$)jQB3e0hEDkA|xF?(~%YK+^K+F1uSxaDsS&9F&xPB<S}oGn*$Cqk3h-K7K0NAm6mhZK*iH~}mG#Nv{00hAay?!LA-J{^7W'
    '`NVfRsHsL=r)&U&^qN>|1BU7vDwg;in&UBA662LrfWGYAEhB3C)aXzDDXukEz1)odX`%U@x^0>BVOT8Ax@nE2D+MQomu%CBJEZ8u*?PMgs^W-Ra+l_1tF9zW'
    '&p8!2r}1ii!R8S$Dit|(n?y-uz|2P8&J7IccH6?wIc7|tH}JOTV;p*nqY!gtduoz%)7&D592A95G3f*z5F;p|W3Dk~GQDl)*b%uZ%Xqk0r>P8C^BeB!^!VUc'
    '6PFeMxtrlLuYYuH0g)K5fU+qd0(|&Zq%<VYix$+C2xx?24>`S~BlM{5g}M-MNidmutj5q(me#3|B)Bi)YzfC)CR((H0s~lL&I?OW3!61W{6XH#oAv@C-dPKG'
    'OWyhonQj_*e1?8vDw<V9?m}?m>v!zVWAVu7@@D!$5=|j@$;>=F2qLIIvRV66{5xq?*gW#5S+sH7n?{IIhR*Jmt?riBfRJGaTUl~g&=4$Te^Mc5o08+Zk&sEq'
    '-uO{>NO2-D;x>5*GSOoLN4ZCjnzsxF)`nZAg<VvAi)#N$ymfA{*?Xly2W;5W3zEzdlWU9+ogsOZy#xG>@btX)hHs4s3Ysc0JtpxIhlMAyzWbqECE1S~8I9(^'
    '7~?J@V-NdX#+Gnk;4MSrg>H;YY=*{KilRc>Yp?!B8bWW*DYs#c|2OiRU|bp1$<_g{aTOLz^-l$(dQ}12iPaqBt74aXk)XmJuP-HjGLi!dLpg`9DITRaW;25R'
    '>l2_hXaR~Xs3Rxn3s;0CuJjur-8SCH$b<R~#j?<k?3hI|SW@a??7gI>@FHP)P@>Yg@#>`g>eKeC&)Tm(w@GN6zL6$G&>tj^^G)Gi7YqdO?6;en*fP-{F$F!1'
    '@G}{1Q>?So>|GHlSLj-73?>NLee@`_)Ow5Ai^oPx2$@Qyu~lX7UY8X{!<M-tnSk6z+;uYxAP>O=f1lV^W_%H&>^}r;(;MEno081@i~~?7YlB^-dBR&3_Quw`'
    '-`r>S{pPFB?{^3S<QPuxEBn~{lVDSzkQPAhHvn?qYk!oU6XJ9CeEQ+m9=BOm=?Uzu)7ZV60)z?PngdeUIcQC>xrk=rcT0_EKaqPz-SE%oGG5c}5q%bCt$;yz'
    'F;vM1^j73Fhe(FMiDhO?6emJ=(&}X!d(#gMW$PFS#|S~BU9v6D5m2<t#;2wH)R!1}aOp2SlsgQLPfk8N@}1+)zx?c|C%bdEcva3GV}qtKyNWdCe{*^3-2Iz#'
    'vlLlLjfhW=VadY7=TuJ&0*mr6Ho=Mppd~QmNk%$9GKxIa3O^mtN@&k`<#w$q7kXlAc=3c|#G;ZFZzz}HV~;VV8hTI^V#V`iMrc$O(;xG5cZB$ur{s$$Y8Vgz'
    '1|!vy6Fpe|+zdt}=ha(H7C=^(=j*b|Kr_pk<l#sp&vBI`@8@Y24{FO_jr!_3G8zyRD|Rhq@0!Rn%1KJH(PW*^nMRvNaV>(&Q=o7r+)gQ{!-SRrW?jY$QChSt'
    'ONo!IKu)sKJOl)$we+%@{dz*0V@2(uoIpL`C!11%&-M!}BCd1zCVs(7iSpf%{ACaF7rz+Xv~u#gBl(614f)U(0Nvbr9nCfGR@#+SEQyw`04lA9lnKKlv?$2Y'
    '0fG{;Ik9PqP~<X4!K+8FA3uBaTtp><JDP681bt2N3t`U?#m*Vvd53K2Q}W)#%p)_v8PddsYO%M9Hfq4YVp6pm7C~5^6=7M$!$;*A;g47NR1VlMksu#Tr+{3h'
    'Q=w=tFjCDl6vZjg(3R_BfS}+Np7ZWf2M6ylvxFZKT^P6(+FDH6fU~cL!~;N<<O#;TfAi0;UcG$%_UV)9tJg2Te)jz78x_b!*kyDg<z<`}f%_^hp*0&UBmgez'
    '1JpI=CEz3n814dneb~Wqe)s1Ex?{pu)DaYAd=aMcJTChOO-JB>_WOZN3Up3>(};gBBtAguq9vx0&K{Qfb&M`m6-Ts#O@rBL_y)*fTRmFyHp@5#4eYC^%rkO|'
    '8B;z#bD}8KBzPon$l|Mbz6MOhyNm4rp}{gf!?3;ZK6Ku%D><u+upbf<#~mQ*sEjS*^Ys4vo0l(~oBJ61L^9m>N3iAp1{6&Giv1yP@r*_54=4mJ*qT~9JvB`Z'
    'pdYAWdQ5hVif`xkXuc`Ki;&fOY}-J?0|FAS;4sIa-Am`qZyp_-eEtQRYdv}S_z%(>UO4dL;iiBVtnSNaB_5&}Gb`$5<12t8Q8{9WCET+xPCA7+(n?sNSORYX'
    'VSq<ynC2m{;aG5}ZV~!Sc7#(T=Lc~%&+*y`+;zS9QV7L6s&uech}P&+%iETO6cwHyv{@TaDId*nly7>Y#0A<Fa>V}!$3|>n8mx>g+_b80yHWlQH*gdy77n*R'
    'z!b0)YDZ|9P>m-xPDL`0q@+X3N$O2MOA*hCO}hvph`)Tve$pFBc37rN)duE>tL?%(ardV#B_IcMFs+s$Y$zb3aDM^%9`Xx4G+tG9$?&}4GQNru7>yZ`Of|~4'
    '3-Y6s%ytsE$HUKu$8M`6p6#i~v^oipoLedRvKauN=36PQ05z_}rFHm+H&4h8#`47z*_->-uIeg;YUVwr?eb)!XpDssc%5&7u4QEPZ9KD8f&?Bu%IzQz`rD9B'
    'TQ%s?Be(Y1Ykf!~3=0QH4hHf5?vLWkj-6^f<D1wB5CjAofDxmcH=KEmQCtG49P`PfBOI+)MK$2X@Z+o^UKJBTvaz7g4$8rax9`4#Yr{It2VY9+zU^N6@(us{'
    '+xVJ)JbgQ)`<$PoJ=|AeBuwIrlt5?~2Td9%r$k1{efs+KON57B>Jg0SYVOl{sjjPGRYyQ>w?eR;?3wF<^KQ2Naj+1xws<}<#+Sc!&{P6rDR>-;S?qIQ8z#a6'
    '{Pk0y8Girh$xEXsY`DMw>;HgzSspg8*|Ja-RWN7SrcL@!v>e$i)S&O7l*s5|l<6YFCw4&MgiR*6ykJNs&2Z@y5yNE3hU=n0FBm^LW&6#EZ?Zd<A?{H(xQ_Ss'
    ';Qf@OWz#9}cvH^3G!?!HxbAQ&FpvO}liuF{4^T@31QY-O00;m803lrXLCPIY3jhFnBme*x0001XWpZg|d0%H?bY)*<c4=f~ZewLGaCx;FOK;mo`mSFwO%4=M'
    'iD|N%#X^A&M&h99CXr#MX%~h;jLDHSF~wnLhN{(~|7C+5iY&0FU@v>sAKUMn8Ir??Y_HMv#pXP|_j~;Ct4F1hk1l!sh~-;S?DSgXe;Pe_@ZgkfX~t7Z*p{dJ'
    'f946N<h!%QTat)eOG*TJv3UL?k&I>&qSyx4mz+wX_Fo8mrYy;*r2F6Z|7I#0jgAT_w)pu;5XDzHU-E>Kv&Ea^x9^V0PbDK%ku8&E-QFThX<6!0Qm!6pUWk?4'
    'f5dGyO2j3T8g49wq#K}uU9+UrG=(K4E+qr{sQjtqTS0i9!ktt^<SinnrDnNC<U;Zl+l+FcmgX8z!$L|^M%G;E{TGR6QUSm-YCZ*FBu5Y#2kexrs0Jd}<%Z@0'
    'SOlSs_@)q21L{>lrDE0hnyNKisy;s`k&l*AY)C;hZV<O|0-x0(wNv(t-W5DwRYw+u<|3!r$Zpay<vLD9a$OxTD-&||{mIGV^xg4`_~dl)^406(vk7pbM7Cuy'
    'sA9=8HhR8ze|#GM?fCC!WKPCGvS!H@OM?jsHVkE{X{_mG#^R+YbF&T*3Xv<iWf?$W3M3g!Mx^x<fP_Jkv^hWm#Xue)u6W5=mMUBV^D3FD4~3)AC}m5~mMU1H'
    '$H>ym2n6Xy&YCaKt7LH^z+7S}GNxwaQiu$gcu6zG+61v{gvZi~>sc+rb1<(9xb#-!ES#B3pu_jp>{0J4umg!&KRrJB{>7_zN6zY>ktNO6lq^}Y2EzjLw|21>'
    'C6Gj{ae~=KXcC47DTP#k>ioid^PFo=vseL;d1W0Dd_8&k7sGi3ewD_TJ20?u7)EP$or0|@Jr2!%D-gR60PJV$j(=<riw~lY0Cf*{&`_gH&{Va~N8sEdW#gdK'
    '%jsW((B9!ok_%0^0u^eSCv1#RCIq}sJMkK#z?&I)kJ>**v5bS$#=%U40h36$q99gD$_){hAD9+FjRc`aE2hT*m6|VUVmJhzf{=VQ_hs84wF-!6QLsE62WQ_N'
    'P2obvyNwPLA+3=^9H1`9QC-puEfhgHGXm)}gt)cfkRaSX1WGMKh&yKAEk>}$i*b06*b^q<9ALAqjjjcMq0>|dSq3O8x(w=k!2fSUVAyvNc>fVRoD?h*6;g=l'
    '1x*Bm1u-K5`MSbqDbU~vImF8>Zp71xHkA-Ul+Qug&^)a<8RP<(1@l3d9ksl>rocILrHQWl18O58Jkv--%iU}^YWQ%w9CcxbjfAfgR%p-4JJ1Iez^?g<r_K&l'
    'iT+kg8-&wG*Wd$2`ziou=(BMbLR{_!Qc}KTkWAsPqDAAaL;*qLphr@GIyJEc49fFkYhp1NpMuB?emtL(;BoXcdK_4jXwLRw8n5pyAGG#YDW-pu=k@+`lDjPL'
    '_;Zd$L<zhDJuA=6oL|#?H|_*EL)um7*)Xo2UtLtr-AR#Hwva0nM$J5?#GV|&Tew)7!bT$fm7BIB!*EQtk`z|~P>hN5Fq-ESiV7mG%rORa&QRn*42E9>d2tZd'
    'Q60T(E&&mXtN9W$_A^sUS;MEMP)zH9uT*K0Ttm2BI>@2jo<NnR^kL3k!!E6$S6UzELT(`c{{nTaml!Y=IPpR;$q)b@4}Bq^Rdfk)xvvWN{+8uLF^so*7dX=y'
    '^^An0kytA4$V&<^O_2`S)22=ZpBvKPY7@=R8!|2++5gPs*gBxW65O4PM!|@F|9N8$w90s=dQfkrzl?9VZtE9qA-3y5*p3utm16mJSpW8>(|;v<hXx%4cy7tL'
    'bA8*+(%Z^~jU2Wp2Mg;qb%4=WYF#rkl)o{|@O-=fh$Uyk&`^b2BTHmUSl*eSl@B^>C9+qE4Um4^G<zQ4j?=fyCy_4rRf+YTgkG+WZ%vDFGvX$m*%lF`mC%A#'
    'HQB}n1!_x@#x=VX^_aFof_7#t(#p#!)h6=1+PUagVFN_I*?-m|HSxgfR6m&oLv14`1Lh%l4wTz2_>*YG4&#!xeuuK1gSook$8u<4u~tW*Q2k;>9Jy-VG-#dr'
    'rl0n`0>`AH@lXk5cCo4(sB;FgsV5f=%`MYjo!2{jxT<PcFs@))ok>;i&D)T>ZDsq%z;O=3YumxVFdy)qc3^dO;)v;Htr`P#I2e~OF-IQ+&&LWP7fZ*#Ld3+)'
    ';GzkQH7u8#E^Z{g{e$JOAA`Nv`&-zn9J)4n%9^N>x_$+_Q&HL)&9Kqq|HcSY{Xl0`y1LhJcT>PQ9C$1gFBM|cu#5ML90yC4f|_xZtDnIb)RO)}AORJ$*nb8j'
    'u6P}y`%Y2S*VsU0HQsiJ^I;wgw`|wucQ(4gRH}H(cBbz21qn;D8||)VI!%RRYh4Vx(l;m@*Q_NW{H`5!f`KV$k$<jBJ7by3KL?ZU($ipoP}_8{bnX=bk``;8'
    '45`5KJ#Sg&4aW!SV25sUs6=zxtGBBQu4T#iD&LsFRYwi})}0L3%ek)c(tK-V50LUTMNne6G3n^*R#WXTZ5ovpTN2X~e8np!AT`QeY!e-W<XKG?#+W-McGPw^'
    '4qahL7K<O>yl$s-;t-jx0C7X@opu@N8ybelo>AS&rhp%9l9eiG!t+%SJ{vTq{<(V@RkhL>N#B-gp*vK*%w1?S!v5c_2}<t*iVtT(6-)QEr2%PzJ`{`f4rlY='
    'e7i%^?4SGpOS8fD2MW|aL(rxDLbm9A#QBgMktHB9nxXB=(D+9IX`6_o%)syg(~@!Q<5C92mg$~4(4Z{#+lzWuM<a4ns)qbz|0U%sfMj?AYY-?704#VHq=N=E'
    'kRfRQ8Ok||AklXP!2)7SGY@n<_3lo=j?FJ{Q+(oqwHs?}zn;OD8yv;%|Fvb=BfqKv-QxHy38Og9L5Oh-i-A9tN?hqgm(U2`d(e(eP7UCW!(~%~ZA9v(Gb9C>'
    'pk8UaX?WJWT1hkhX!^gwQT<^`k+5dee~>OO-QS-&$w0+9`L#w8C~)%)McJ>?DW05GfKcVrC($?F3lY}ZGvk1kIB%yr%%3%q_f9o@+B3~}?+}E5KFk{)4|)LL'
    'INFl^@VBeU<Barrm7v>f!J+Pwce+2#ob~&uA?QOF`<vcP+nB_aXyACpayKjMj^tYtv}WM$L9_L-ZNgkHks59E+KQG`?FAgQ3b}DNY)9xdtphiV)wKFG+r;$l'
    '4iZ~Iu_gzQ&Uw?hjeD(|588k`zX(V7>)$R0sQ8)69FqJWPsagD9KIGUwIq68=*Dh9TMJe2zBTV?<tsbog1oT*2M#kJJ1SDY&lhGSUA<99#jf*Q9DIwT4%X^A'
    '^42r`hKS}tUJ&zI-+8b1M{8a9Z|!5srKuIUoinFyK)U}=Dkk>D+48mJ%64q{0BNRnuE<QV$ixnk{2*jXaHd0kV3$FS%QpPKxku~`<#{zrq6LmS+&=_FM{-qS'
    '&OgB~2_=q7Bsa-%9;1lj*rlx^qA3P2dwd+A_=1T^d~<vUKXA-NuG<ezr_NcY##yJf*PUQlg~S93bAPO%B@Yflr~=Nkia`^StOZY)nh*T@!JzG~Sys%0m*zQL'
    ';eTxu-6yE-tE|LlS=Y%|q{$UdYJfr`WTdfr0&k6=00b0NWM2Q10UnI(5X$^%rFX;R$(`y)IlD9bAn3}V@#4%p1x~zY!3lW>dUAi7*LIxuy)e(~W;N{9Ooikq'
    '{o~Wq#S8=vdlO>DXKJS+r9nX6JAzBsPe#p6gC#9D1-|K{JOD<nO5lg8g!8%m7YgIzxt>1>TY3K*8<g;xi^C=|JqEjnjk*@YxD&_d1##@!GNcZ)rpMMd!qI;L'
    'P)h>@6aWAK2mk;8AzU2evdY{W005w5000XB0044zZeM3%bY(7ZdA&W`k|Vcu@ADPC(nFKpCTB*r6^AamY9p;G>youwE6H{|p6bFhK@yr~cdIYlnc14B{6*fB'
    'Jfxf|J*Dym^J6&|01fno<Zdpm%4&!P4h{~^9S6v#&(52wJik%dxy<%KabIuq?3ZVseDcZb^2bJ2bt!_4sAcf_^`HOnb@1lJ+b>?d_&TWan^FeNF8K2G7k>`c'
    'Didjt<h!6QRk{^HnkUduNq~?gN~H6%vu~dMEe}Lf=cRfOF#bVhTWAPUbt6mh^zZmtWmT=}CQ&)Sn+IQrl?ddWOd9^YfsR3z@AE1UfSiIq&g2fT5J4fTS_CT@'
    'RO0Dp7zGmt8ICD(Xq0yf0GENtYFVnh+)4Ojj*C1~yCN@ZfVU|`S;@0?39DGaf@`&tf&OZKM*;r(kZ012+lp!nD=<HQsPc?K6r#ot2ErToX*w0DsMmmm`CV<B'
    'TBY_^b5oRgBCE=_+}l5Kdh_>#D%L8MXJ`NT^6krDNmESX7~A4_Ixl6Fr+Yb>&S7D&-m@3qfBEV==ttepgHSXpRmZD5xtkaF;n^QwzJ2x8KRMs`K&th9jGG_J'
    'y;{LeO6qxbwvubWT1;?})5Tc;|0`wPl$oK&9KL?`>(8kJU?NuW&3!Ga$#gp3%Da`?0Ao$28d6gy6CaA9_dLtrO$^EB&~G|dRgSb1HMLiTOqStJrKzf9l4q+b'
    'G*E$?RhehF)e~H#Kf`<af&UAc<->*DmpQk@K!6H3aWakC&Il<ccB)_m5l>Y_^L{s6x421VuOsl`ikpCGfe!GWxKa-?_+4<}0HF=a%UC4H4T>SrE)LE~`=w;3'
    'KX2>c0N{$1EMWj_SSj=MS|u_Td!bT|^-Z3q6XwqOyRAyLlhElJPJ_G*{Lhv7<j(UhFIVw9c@qN%)N%!YzY=LBogP_U<9y-Q2>msI2v({p^6cs7y-Zn>E49gB'
    'fr&shQAkz^dsQ`{X@JxzsFjuYZSW_U4Wth=#h>I2XoLb+iJF0C2UP$nAj{_=&HkvFrED@{k|@ZVx@bTwR2c;zhe)&tG#e0i`CZw--$0bxohWbPLI4*pzX8sS'
    '0BRzO8khw)9drOSYmOsz&<dN;2wFa4JqdNKWwOm+g{f%;aqRS)=>JY>fLc2U&zUccED^U0kc;3e=>L+wy)4VToP;lW`f?@r@V6{cy#f)L;HcxPq=ZjpfEwWG'
    'KTw%huu;MD04&3#oqNjoILPd7;ok}Co=Ve>5RCKNB{9HM3uJ;jwsb|ZO15$*kRvv$87iO|Spg*Q?6dhr=&%l{rz*({VjwLt3d{!J*MO)4bHLWCBHxrxKN0t6'
    '6Q&pW^tV6&N%un*DC|fy%z&#VZQ^{=JAxWSGfexfx1-Rj*XHymP6H+a>sFGeP(!anm*1dcx5*jfs6y=6Rg6wgV2Tn%GzL`*JxMXUaQ3*D@Zsv(8&ft3QJQQ8'
    'ZUe}3%<70ViQ5_WHLF$Pb(MROHUd?HtIkNWkN49%R@08b+EZA)9RdEv799?MNUC-U6fcaR#n=z@@jEmtwb&KFH^7+SUsT8#rQ9fVhF0Kw6f(^NZKQMdb&Sa1'
    'KWV-}M@Qm1p+9K)V4GL9g8@xM4iQ*;LSOZjTEu=AQ0(bn5mX*zfDGv8R2^Z~7Cg9Q#N5yo)E)>)DQ;A%RstkH%Y9uL+VR&~H{!p<5g?spj(0f_H3!~}Gf*@1'
    'olGtA#iRh+4>JCXU#w&eHl%XZ5XtzJVW8`|C{Qg=-iJux5;h@~*`(WR3R>pUU)A9MLYf)Hk1+^EJ<P!45M(Nf3i!TV;0{@1GO+3yQDl04ei>g}T;TtmFo7k?'
    'Be*AqY~VGkYU`@&PlNBo?&j%l;68%pl_hK(Y~2buiMEXWY~X^m057}3UI}tx1pY4g6nOwbT{WQSz-Z1bR4@`Dpsdy+0Y8Hrv-n1Wrz1n)3!{M1C+T$)YharY'
    'Sfy@zF1+Q|<^7_!ezTLq;I4t4(0e51(;Lgog!;BY6&0gL86&`Kt-x^yK@J$&^2jV>+tOsoR%9EwItE}l+CfwAx{p23`q<*1ErVll7lWvqQC)?L^bBu64c!8D'
    '4vt&{3pS-5L6O_8S>;Wz0$`vZfZ418^#QSQ30{9o4#fC|52Dtw27Rpn4jP*r>`pRk`#3Jfd1#%0ImTJxbpEbXVEt?G=_c4RUp2d;(s~5E4U`4&Xsbji_BbNo'
    'Vw9%kXVd55U$YSVB>75Zn`PM4>)CI@se>H_3JmPbcv~n5zBAtvLvt<&<vLZHZ5<=IiD9)<$Rrm{h2dv^Dx(kFxjODXdfeFD_3A$aiLYc?3KT6+AfQuPmkDTN'
    'eQs49!OxR>_)tTX-;-;fZ337OT0Q_*^tNEc^e`&NqzTZ{2>RW1c*VV~Rw9b~fNf;e>B_s{_k~Cz>-Y3yb4{F%qJuc$L1wLb(>QbIWQQ*DRdrv@Sqe~;B63F='
    ';mC1KgK#!8?q<|?O3~oWW~Ib1B#b(a{5jJ_OBjKoKd%i}k^|cAAs}X~IdlcTJ-MAxml@kFbh%MvL(A5F02Qc;I2r>cA1X#_0QCyMnjte9qH*@&Os_qva=fM8'
    'Sr{P7&3*|`xfA+sxHC4@GRFWAK0~M{iW;>BQ$)utsA1?&9zH;>ss=x%oY!}?ua*$L{y3&=JdByKwG1Gu!w9(~DD7`|D|s7Zh|<t8UXJc$t1IkAbf6k5Ke>p4'
    'ORH&40ND5QJUjEkDj0H+nSIGcfp8JsTNsv#`sqJQm4~MZI&ZEoVq<uYt#-K#F8i3DW?K)fGq8LQtAj~FPIsXA0LG7vL@QezTO@5Lx;>|?Y?LMroIacBj|FD9'
    'DlH)nfTc5-r`aD+Kw1rY8t9->@dK3^1owqZ0E@oT8q+#^U+w64Su370Pi5r`7i)0VL|v`0w`xJ_`Bh&v>_1L7a0+!)Ihgs5D2PvkFCbFIXrMIdnwt_f0E9J3'
    'n@a7aasNrcz~}|P|MvAa^WYnBbwz-la|5Qm)W9eS!>Jsy|C~vu>^&%vHi5F1wc3mMp;bZa;Z;G0u~n7g9ncxoe&3%+U^NPpz|eynyEGT8stbAQMmVa%Xjo*4'
    'oY>J(uu@4q_1#sT*Y@$g@hWh}{(?34Fb_uv#`pexXTh-AxQ^-r^?as3inNg(Z@UmxHOke)mcx>4%zBW;2E*ad50<7WM?oR{oNpvdr#qw8z%)5bHAU-9VlZxz'
    'klv1sAMhS2szp*A@gI-a8RsO*^<>lVqnyV!RJG`xeOP#E$3;%aX&aZmf2Z@qq86mO#VXEkegLI-Sov%7Qo$HdhM4G~oFcW^FsKDhTpJy<DJV)OnEXIOG)4P)'
    'Lh|DT&hJe-&}V3Ne-F(mRSdg9b}dWpV~MO&(M}rD7^BiM-ZL8_px-kfG~_PeH<S)vEb?2H1I}rGj7uR?KxSmp3z`h2$6$Zr45%z1tS*qTag~%Jx2BXy7@`3M'
    '%^df$%6lc>g=d|VMt>so7wuxAUaWu2H~gdC<`qyD^agNn-bBt>1Hj)u{e%h2a~(FL&&XkP3IYlP!?PjL*5^8oLdT=X2u~J;MvBfRhcgH)EFYIY&<9G62s@{w'
    'p5D{a?ijfCxRfyJ0q@1Z1j4s|j617uD<`ftooIC$IX1@ICxT3)cr8a%OT?^uZ!`^RMAOC|Bm@8ClTW~psY_Ak<aaoyF8(n;z{W!(pmxStZrJDo(9)f^=)OR('
    'kcc@R;1i2hRU=UgUR~>zvO^h|R2xg`NP@sixY(h@k>g|8K1@+_m?2I+gz&KrsvS$lVyCK|sFQ7+m-sjA+{Q<N$cXc^?)8)men*4b`D`5LX`5Z_e((o$mUHSt'
    'XoEG<h(CCsM%C8sB6tC)x11UKCt*Eg2f7?Vr8mM-*I-j?^VlN7fY|0RroNcyU2sH-fJ8wG>ts4+_mgfHBXSr3@;nuuo2vRAW-^g=_)e4=?spWDSqew`gWlI2'
    '$eYK*AzsNbdT=9b3!W0KaEC}Y53?A@n1(O-S7%4OsPfq4M1POP{Yf2_V6E)^;Iu<N^!V%@H~17Jdg@MVkmo_if%kZwh^jMT<O)~Ej;&o-d~zM2C@(rrb59%>'
    'Ru&_y(?EwBZ25s+ZdC`l-?odZl%1pMK_zkI;QENH0(^r{{4v9wgJuKf7{2B_oC6c**xc>jIaBvbV7eiV-kSDPyIoo)^#OR>!)<lWrCAis=IJv|mg0`dX8pqI'
    'rQ=xhAuK9^TX`SZ{f_Y@T%uZFKAaN>Hx&nL(ojZTN9#xl0O7^V^?e~H+|e2rYV)UIoyYJTE5RTA;QEkcV$ld-0RM&~vgwe-!P?SUE6)n|orrasMli#y06UqX'
    's^cN(qvr^=a_V^!F`X@wi_y>6ceBmCT<&PrZ6q-@7TF&NJ8h=yN@^jYL-8r`4si;v?b_Qyy(;KphVg;?@GvAg#6J+oPA((lX8tyPemNcA3wvl6Q}0+8h4w5p'
    'PDtpmrR<S#m?X};1dO*xcF{+|bm#&$mj1kUB?1?v;gEMiA)juzy0|v{XaY2LVJ;5I0L}3{j2j3hs4j2aq&9Wym>%tGv)#_9!cpxhlI5ft%39Pf9rAqZwJh7b'
    'o_5Sk1GXip(3Q5@wYF6%>{(-dN!Qz^a{<7nvd%W5sVg}5(*Z-;$}pvYIf;aX-4oG2{}p?NX*x-8gTjl;&wlx<Uw{60zxjJ{lK^n`dFb1IR6Q^`tjk5mvKlA+'
    '#2d8}nOe)Lbzu7FQdq~54xx!6_HiIoc~d4fncT-i4|04%5({o6=J?f!!+2+~$Hm?er|MA$aHPyOU<h0+R%M>42a$*zgyY9Xa8(cdo#-HIM&&-HI4Il!zoz+&'
    'if2>DR|nMYG+*cBl$&A?noHBxMcle*mEt2p+GO4F?#h0-p2G)KOuRJdC_D^(2Y^wth1A(<J=E^*2hmbX`+Jy#7Jl6u{YV=~l}ShoyS?u%UPp%<n12Tf0?d-n'
    'Z>;rfEW=&&W-%{9{|ptvU2kq&QM;HWrGOkJ@pR6_*#JF@oAT979$NrF#=uPBDZSn(?i*V+amQN@869S$QfHLOrT6CTSIs`7s*_BH{R!IO6F~Py_F(tvWNd(_'
    '9PY=iR4uJLU6~G+b*CmXgnBto>Fi;k<hX<%sOQ1TR^%+yYKIvhE;H8FAZC|EH?B*uA)f$SfwcE-@i8dvr+>+)XnI$qlFB};VozWnYrzG8Wlr@V3N=4iPMrJc'
    'C#>w|(wA?z29o$wXzKwq+rflbYKvu&zr|Ci6pVWr*tCGj;_V8F*D!!l<wj^LLiaYHAD&_HO^r&?iBs^FYc2DN>K8TEC2)Afh#NchU(kfrm#UhZ#kMtzl>Hg2'
    'T9gN}?A<COqb(%5$bOjumshuGv`J@h;3O?gCeujb2POLV2Re@(B;6bs1H4*eHEZDx5XTOjKlpHfao?VH`t`AA0341tlrwZskPu$y-i1E~FJB-d7+c>-ZugE@'
    '$o-WjP#8aIpy<J}4bMV8?O;kiI+lcYjEF(T)W-BPvoaFVJ`&q#znyxqo*~dPyWWwErti$!8GE@*eWJy~T#9+?UXGqbpvsiP0lJ&$Jc3S_W{Jq~2m+_{(a}@+'
    '<ymB{2kNtqOsatlWtq%@394~6L+r<+VohpZHMxQ}=uO;ocEX+$_LIFghf~-%m)YX+-cHiG-&wD!8{JGUPT5V8EUp^T;Hm`dUR@bdN5T8Ysq5sJi)T}pCH<1T'
    ')4+}0Q*!}#EBH=>3=|=-U1(h<a%hPAt`pn%=P^#QdiY3Ey_Wz&g>p6NT&IXSw<M;~#Jff@^nLjHMAW@KF?DK^tu$diY53e=XtB_n;$YJ|?5IeaB>y-y8MVid'
    '2Tmb-JJ4jeS^f@lFIM{#I$q%zTL6^Z4yvb2Y0S)E9rUNc8?N-n;%k%L5#}7Mb$+N$PJk<U13Ge+Zl%6TOV<KcIb9W*TUM#c1bj5HW4klydXrJuZ84Qu6W_z+'
    'V6y#fyY+m|DC{-q&Qp(Z0JGtWPkYkbIxNt4+V{D}eJ|rS`h>H7*CGg?BTf9W9oOTaulh)s@2dg|{`FOMHkc>}{HsB-p`LjE=qDegpLaBAN6N7PGa`de)~c-P'
    'C>37D^N#Xddp&&U`ijos?K@epeJ>40@Y}HJ{(lcL;(Xl=f$y&_u4i}fj|su=rpqP%_a6Rx*^RoeW27=2m^vTsy$|^7cT0lWIn6T%fCGnrT^}-UcvIfrE~;iX'
    '@s9V};J9~Ow_M(KkLg%pvyR|{yvUyYO&?E5|7(n34zZDp6EES`1HJ_YWTgnWqYgAh(WU`w7U`lJ{3+8kuJ7?Gq$sxc&_aKxq~i2yO_6X_h=h+QLGe|xGXRY&'
    'U7yo5Bs9e15IIe$3F6<`JJZgTv{+1|PQ9M_0_(>wcHC7v=6b9O(DcxrMXEM@0kSuVJJFTX@tUc=XL3ix?SuWy;S15@*)q%%cCIjS_}JDo4&c5te|{LjdVAGd'
    'Q#)C&@Aa~~s6(BPukB>4d+c-o>t5eOSob@hgtcI2TntoD$f4qigJleI^y?w#!%z1O_<i;u083Wcrtn0)6N1)X8TiKZVxwis$;M6^Y)kZ!i|T=N%Moymy8=Fw'
    'lVpLo>vR>!|Ecc<Iv!Nz{qPySJ;K+$W|w$+AL^Ut;TI;0$F3T`cd~*B_Vfrr#{OHT@Al%GCFG(-fj~E3preUNq0z@r-0R95R4h0($iHGviUJ~{+>p;`ad1ni'
    'G$Nwr6dhk&?%YMTXNuv1LNauMqP9?=D+<w2WxzP2L^h@~NndTodhK14eCUQbZENHlE%thh<#ficqIYkY`xnrAUq`N;AGmcs61p$s;mAH3iQ*SJf*+cp%_Epz'
    '%jJ=2+#HePpu1_B(V;_o=2Z?Y#5Ni%>RIf!UfGA;PyM-@HtgnR-R-0>-j00VNi!@)QVh{({$MedJBYl*z+xbO^yod<(9oj^{NKoUpbPf;Ozw-WtQgU7+YX3@'
    'v49Ah|MH$x=^BAWtJx29Yc-2|UThvY=%n@WtT+>a+1Zuoo-2dF#`HHHEb}`A2%t%85%OWG(fUKn8>r3MAH9fxVD}7;D|Wp)p3ZnKs<Z<-^LzYiYJ5ys#6J&='
    '9>@zXDyjsURFduml40{6%HdeNqPGV$|AJCBVc@YUlc_Ia?#K_SGQp~<yu^wJIz|Rf!!h2~?DG0xP^i`>8f*!|5ktKNtF_t2Hr*92bi!=-vxRrlf^uc5?P$bZ'
    'gX?|hLUE~Wb08e01IrJmMW|G&^W_M{odkO;fXx@+wra_`y1jNIH=8dpk(z0!Oa_Ja2uGqBBG_w*#|yx}O~o8ggAyrfZo?!5MS5*ure}U+C*4g+oQQv`4a&jf'
    'it&3$Q>=`?VfBIbILL&ah(j-p)b7qmhKX)+bU%&Bq%%E097@xih^P04jJ6bR8>VtVkj!ld)5ZMupViT4N#G}=Cs%?|X&af5>6)Ee5~$tMD_3b;Uxn@IGRibt'
    '=(vLYp!cyzFI+FjpEZ%I>G`Gn{OrJGI6bks2d95})djjuA9zD3c?-75+E(|~D0@i#ikANLQ>k)JbvAWA<D%8Sym}KztkP3Axp}^e`taLc+7>0MOd8<AxpxSB'
    ';0RcNisOL8d9>=Cs<$zEzz&k+5kC*-52|SI+)D5@P9M6Gsd7@H9Nn1B_Q0GEZoCay8E5;@m%gNc$arlQ_UTW8z2vj`bLDKr4^KbwZBaS!BA7XuP+XFvZCk;0'
    'e5iaJG5{l$_!<~#rlRu@9^Gxiw(5SDs_fR@P`8V4F6o5f{D)j+lXdu>9w3}P2EqG+==}KCENo{dyr$9c-Ba8v^M2y|FRDOlOf+$$@Ggw#-6VWOFVB{?->WzA'
    'moLBi`o(uIzntP*77xx9MsM2ZR~GlqQ!Wp@mPrvY&d1T|&IAN}m}5NmKm}2*tB#3(&@m4LnGUO`l$+4>Ie_G&DN=i&Z1+SX_iR~s+3y1odY5dw$$6AwECFes'
    'kqg{>hqR)F?&0#i7l#{>m>D_J!MG+7#)GA$mu>cfi1sV_=xlQrn001Gd47o@onDPM(ze1_R%MuPMHlVR>rkLX+hhS6X%nA|`sr_+dogu5Icm7y;_a-oQ2~mV'
    'qNn-rwL+uyOzDgh!9TXFV^jdl2F@O^Z;$JdiPr5F*{g07rgyZC1}?kVyKXI;Yxc#vZ=S|yFk0c$wMvM7{~yYm+7!-5l~r}89GK0V$1vmJCDH@t%zI&UAZ=l6'
    'cJChLN8}SY=w*m30i#xW>ZVGJ^V1zM9$IsjNK*j93jJ4P+eTo1h)L{DXQF0HGTm?;4M$dOxBkuF4(Q%38asIGA+h%2hwW-_u|6`-?*ten&6J|R^CtbE@ce~N'
    '(7nN5<zyu}QGu2v#_U8KYk#DeixuAS;qDWDaWbL{8B5GBjC7mLn7A__Zom7;<D=hx|K`o>w_wQPH*a5m_3G=F-;M!qpX5lkxk_ZU?2nCttxSt$_y*!}l?I^U'
    'k__J~ly^n?^mC$W2n@h;P#gWq3)&H?QJ(?QVw2^SQU3!7WI5{8Y$eJSzwd$Xc2K0V1UW+Y7KBNL!}rh`ukWjzFTZkbb)lmaQo{JC2NpbnpR>VdViQG0hC7ip'
    '^nx`OM`A|zo2P$%t<$yqE+fZ5bv}+czeZvU6=u35RPPbU$|0P8-&E%Dq`h#dC(L6X1EkSz8kTxu^2NDgJC0@VZ6(V=W?TP26w;1&8{3)5@Y;a_zu@U7u#BP_'
    'pULj^@CNGHUVss!N>u7hNhI8&gi0N%NPGSiaF)Ciyv)^sHG+h~PH4@2aC$4Y$mMTee*5hxOlwPKY)eiORc&r&T4A0t#8{-6u}A}>$_+mOF(=${c-1~5hri~A'
    '_U^fj%DhYO?z^x&hM)2|cn!XHBmKgg))Zv-syF~w$&R5_G58ekX<EWuV#OI+%Q6hSRgND7pI~QsY~+ipj%>Wb1R8#e7k%k4oSMS#VYGUps}<0w*66Q%7`p?A'
    '4P!DqpGBvyeg|G~VfPQ~VVbPvov6D*k;fDxFNch;PY?IseH(#tfDF^4k0JCPDr8v+U%q|&dJ)oV-w}mCOMDKCA8+aj!e_qxp$3Yz2J#43;M-1k2HE!)nXLaK'
    'cX7n=>ugNl`_pAgsjD%1PrW+WTc7{X?stk|b&tMNt~by3%&Bq2JwLLckqxf@L9BFq-QVQSMhBT_g9@^t=Q;=j7C;UdWq=+N^i-`O+)2uHR2#YP2ES%g*#5t~'
    'z_;AV8D7yVDb`)V91hV+U-|R$wPN1o;!8KAx!?*t#(nVFnIrYV5Fi4Cm|}uBrtWc!u5%oRI-sNX<y1XkhkAPU-%v{d0u%!j000080000XTqXA9snTQs090H7'
    '01W^D00000000000Du7i0001Cb!2IDUu17%crI{xP)h*<6ay3h000O8001Fe_(94YP7444dn5n=7XSbN0000000000fC2qv004Gna%pCHUuR)-WnX1>X=G(?'
    'V`VOIc~DCM0u%!j000080000XTpZ)F%G?_O0H9<501E&B00000000000Du92Z~y>ub#7m0VRU6KaCuNm1qJ{B000930|2=I004!I00000'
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
    ap.add_argument('--profile', help='Perfil técnico explícito, validado pelo núcleo verificado')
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
    if args.profile is None:
        ap.error('--profile é obrigatório para executar')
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
