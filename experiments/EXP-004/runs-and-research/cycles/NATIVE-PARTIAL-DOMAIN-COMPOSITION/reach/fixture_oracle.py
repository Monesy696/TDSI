# Accessible only to experimental native authority and offline evaluator.
# (shift numerator, shift denominator, range epoch, current source candidate,
#  whether the source can respond, independent downstream affine calibration)
WORLD={
 "far":(6,1,2,1,True,(3,-2)),
 "far-no-source":(5,1,2,1,False,(-2,5)),
 "edge":(9,2,2,1,True,(7,3)),
 "edge-no-source":(9,2,2,1,False,(-3,7)),
 "stale-range":(6,1,1,0,True,(9,4)),
}
OC=((3,5,-3,4),(3,5,2,0))
