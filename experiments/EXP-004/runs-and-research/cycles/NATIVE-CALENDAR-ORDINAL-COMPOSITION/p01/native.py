from calendar import monthrange
from datetime import datetime
from dateutil.rrule import rrule,MONTHLY
def native(spec,start,end=None,count=None,month=None):
 w,d,p=spec
 if end is None and count is None:raise ValueError("bounded only")
 return rrule(MONTHLY,interval=1,dtstart=datetime(*start),until=datetime(*end) if end else None,
              count=count,byweekday=w,bymonthday=d,bysetpos=p,bymonth=month)
def leaf(y,m,spec):
 return [d.day for d in native(spec,[y,m,1],[y,m,monthrange(y,m)[1]])]
