"""Hasilkan mini_fields_preserved.csv (200 baris, header = CSV resmi). Jalankan sekali: python make_mini.py"""
import csv
from pathlib import Path

HEADER = ",SrcId,Rank,StartTime,LastTime,Trans,Flgs,Seq,Dur,RunTime,IdleTime,Mean,StdDev,Sum,Min,Max,SrcMac,DstMac,SrcOui,DstOui,SrcAddr,DstAddr,Proto,Sport,Dport,sTos,dTos,sDSb,dDSb,sCo,dCo,sTtl,dTtl,sHops,dHops,sIpId,dIpId,sMpls,dMpls,AutoId,sAS,dAS,iAS,Cause,NStrok,sNStrok,dNStrok,TotPkts,SrcPkts,DstPkts,TotBytes,SrcBytes,DstBytes,TotAppByte,SAppBytes,DAppBytes,PCRatio,Offset,sMeanPktSz,dMeanPktSz,Load,SrcLoad,DstLoad,Loss,SrcLoss,DstLoss,pLoss,Retrans,SrcRetra,DstRetra,pRetran,SrcGap,DstGap,Rate,SrcRate,DstRate,Dir,SIntPkt,SIntDist,SIntPktAct,SIntActDist,SIntPktIdl,SIntIdlDist,DIntPkt,DIntDist,DIntPktAct,DIntActDist,DIntPktIdl,SrcJitAct,DstJitter,DstJitAct,State,srcUdata,dstUdata,SrcWin,DstWin,sVlan,dVlan,sVid,dVid,sVpri,dVpri,SRange,ERange,SrcTCPBase,DstTCPBase,TcpRtt,SynAck,AckDat,TcpOpt,Label,Attack Type,Attack Tool".split(",")
CLASSES = ["Benign", "HTTPFlood", "ICMPFlood", "SYNFlood", "SYNScan", "SlowrateDoS",
           "TCPConnectScan", "UDPFlood", "UDPScan"]
TARGET = "10.41.150.68"
NUM = "Dur RunTime Mean Sum Min Max sTos dTos sTtl dTtl sHops dHops TotPkts SrcPkts DstPkts TotBytes SrcBytes DstBytes".split()


def fmt(s):
    return f"{int(s // 60):02d}:{s % 60:04.1f}"


rows = []
for bs in (1, 2):
    for i in range(100):
        blk, j = divmod(i, 50)
        cls = CLASSES[i % 9]
        if bs == 1 and blk == 0:  # satu blok melewati batas jam: 59:50.0 lalu 00:10.0
            sec = (3590 + 20 * (j - 20)) % 3600
        else:
            sec = 1200 + 3 * j + 100 * blk
        dst = f"10.9.{bs}.{i}"
        if bs == 1 and cls == "Benign":
            dst = TARGET if i < 90 else "10.9.9.9"  # 10 baris pertama ke target
        r = dict.fromkeys(HEADER, "")
        r.update({c: "0.0" for c in NUM})
        r.update({"": i, "Seq": i + 1, "Offset": j * 10 + 5, "StartTime": fmt(sec), "LastTime": fmt(sec),
                  "SrcAddr": f"10.50.{bs}.{i}", "DstAddr": dst, "Proto": "udp", "Sport": str(1000 + i),
                  "Dport": "80", "sDSb": "cs0", "dDSb": "cs0", "State": "CON", "Cause": "Start",
                  "Label": "Benign" if cls == "Benign" else "Malicious", "Attack Type": cls,
                  "Attack Tool": "none"})
        rows.append(r)

with open(Path(__file__).with_name("mini_fields_preserved.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=HEADER)
    w.writeheader()
    w.writerows(rows)
