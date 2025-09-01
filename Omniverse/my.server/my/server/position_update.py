import asyncio
import omni
from pxr import Gf



async def move_object_from_file():
    object_path = "/World/wsuv"
    stage = omni.usd.get_context().get_stage()
    object_prim = stage.GetPrimAtPath(object_path)

    # 打开位置信息文件
    with open("D:\Work\Omniverse\projects\positions.txt", "r") as f:
        positions = [line.strip() for line in f.readlines()]

    fps = 60
    for pos in positions:
        try:
            x, y, z = map(float, pos.split())
            current_pos = Gf.Vec3f(x, y, z)
            translate_attr = object_prim.GetAttribute("xformOp:translate")
            translate_attr.Set(current_pos)
        except ValueError:
            print(f"Invalid position data: {pos}")
        await asyncio.sleep(1 / fps)

#asyncio.ensure_future(move_object_from_file())


def load_model(initial_position= (0, 0, 0)):
    # 定义一个新的 Prim，用于加载模型
    prim_path = "/World/wsuv"
    model_file_path = "D:/Work/Omniverse/projects/models/white_suv.usdz"
    stage = omni.usd.get_context().get_stage()
    prim = stage.DefinePrim(prim_path, "Xform")
    # 添加对模型文件的引用
    prim.GetReferences().AddReference(model_file_path)
    
    # 设置模型的初始位置
    xformable = UsdGeom.Xformable(prim)
    translate = Gf.Vec3d(initial_position[0], initial_position[1], initial_position[2])
    xformable.AddTranslateOp().Set(translate)
    
    print(f"Model loaded at {prim_path} with initial position {initial_position}")

