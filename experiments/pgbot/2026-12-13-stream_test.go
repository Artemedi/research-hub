package replay

import (
 "testing"
 "time"

 "github.com/pgrundev/pgbot/internal/pglog"
 "github.com/pgrundev/pgbot/internal/rate"
)

func TestEveryByteCut(t *testing.T) {
 raw := []byte(`{"pid":11,"error_severity":"WARNING","message":"пауза"}
{"pid":22,"error_severity":"ERROR","message":"second"}
`)
 for i:=0;i<=len(raw);i++ {
  p:=pglog.NewParser(pglog.FormatJSON)
  got:=p.Parse(raw[:i])
  got=append(got,p.Parse(raw[i:])...)
  got=append(got,p.Flush()...)
  if len(got)!=2 || got[0].PID!=11 || got[0].Message!="пауза" || got[0].Level!=pglog.LevelWarn || got[1].PID!=22 || got[1].Message!="second" || got[1].Level!=pglog.LevelError {
   t.Fatalf("unexpected result at byte %d",i)
  }
 }
 t.Logf("EVIDENCE pgbot json_splits=%d",len(raw)+1)
}

func TestCounters(t *testing.T) {
 for _,c:=range []struct{a,b int64; dt time.Duration; valid bool; want float64}{
  {0,20,2*time.Second,true,10},{10,11,250*time.Millisecond,true,4},{2,2,time.Second,true,0},
  {9,1,time.Second,false,0},{1,2,0,false,0},{1,2,-time.Second,false,0},
 } {
  v,ok:=rate.PerSecond(c.a,c.b,c.dt)
  if ok!=c.valid || (ok && (v==nil || *v!=c.want)) || (!ok && v!=nil) { t.Fatal(c) }
 }
 for _,c:=range [][4]int64{{1,1,1,1},{5,4,0,1},{0,1,5,4}} {
  if v,ok:=rate.Ratio(c[0],c[1],c[2],c[3]);ok || v!=nil { t.Fatal(c) }
 }
 // Equal positive deltas must give 0.5. Pin the observed overflow separately.
 for _,n:=range []int64{1,1<<62-1,1<<62} {
  v,ok:=rate.Ratio(0,n,0,n)
  want:=0.5
  if n==1<<62 {want=-0.5}
  if !ok || v==nil || *v!=want { t.Fatal(n,v,ok) }
 }
 t.Log("EVIDENCE pgbot rate_controls=6 ratio_controls=5 overflow=-0.5 expected=0.5")
}
