
import asyncio
from aiohttp import web
import omni.ext
import carb
import sys
import omni
from pxr import Usd, Gf, UsdGeom, UsdPhysics  
import random
from collections import defaultdict
import time
from datetime import datetime, timezone
import math
import numpy as np
import gzip
import json
import math
from pxr import Gf, UsdGeom


stage = omni.usd.get_context().get_stage()
prim = stage.GetPrimAtPath("/World/car_1")
xformable = UsdGeom.Xformable(prim)

ops = xformable.GetOrderedXformOps()
for op in ops:
    print(op.GetOpName(), op.GetOpType())
