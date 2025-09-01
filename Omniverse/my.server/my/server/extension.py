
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
import omni.kit.app
import math
from pxr import Gf, UsdGeom

class ServerExtension(omni.ext.IExt):

    MODEL_PATHS = {
        "car": "D:/Work/Omniverse/projects/models/model-angle/xor2.usda",
        "black_car": "D:/Work/Omniverse/projects/models/black_car.usda",
        "white_car": "D:/Work/Omniverse/projects/models/white_car.usda",
        "white_suv": "D:/Work/Omniverse/projects/models/white_suv.usda",
        "white_van": "D:/Work/Omniverse/projects/models/black_car.usda",
        "red_car": "D:/Work/Omniverse/projects/models/red_car.usda",
        "road": "D:/Work/Omniverse/projects/models/road.usda",
        "motorcycle": "D:/Work/Omniverse/projects/models/black_motorcycle.usdz"
    }

    ENV_PATHS = {
        "Road": "D:/Work/Omniverse/projects/models/road.usda"
    }

    def __init__(self):
        super().__init__()  # Call the base class constructor
        self.model_last_seen = {}
        self.model_removal_tasks = {}
        self.main_loop = None
        self.port = 40000

        self.road_scale_factor = 0.2
        self.model_scale_factor = 25

        self.MIN_MOVE_THRESHOLD = 2

        self.drone_initial_position = (0.0, 0.0, 10.0)  
        self.drone_speed = (0.2, 0.5, 0.0)  #(0.5, 0.0, 0.0)  
        self.start_time = time.time()
        self.fov = 90

        self.load_times = []
        self.move_times = []
        self.communication_times = []

        self.model_positions = {}

    def apply_collision_to_meshes(self, prim):
        if prim.GetTypeName() == 'Mesh':
            UsdPhysics.CollisionAPI.Apply(prim)
        for child in prim.GetChildren():
            self.apply_collision_to_meshes(child)

    def load_environments(self):
        stage = omni.usd.get_context().get_stage()
        env_path = self.ENV_PATHS["road"]
        prim_path = "/World/Road"
        
        rotation = (0, 0, 70)

        
        prim = stage.DefinePrim(prim_path, "Xform")
        
        prim.GetReferences().AddReference(env_path)

        xformable = UsdGeom.Xformable(prim)
        
        xformable.AddScaleOp().Set(Gf.Vec3f(self.road_scale_factor, self.road_scale_factor, self.road_scale_factor))
        xformable.AddRotateXYZOp().Set(Gf.Vec3f(rotation[0], rotation[1], rotation[2]))

        async def setup_physics():

            await omni.kit.app.get_app().next_update_async()
            self.apply_collision_to_meshes(prim)

            xformable.AddTranslateOp().Set(Gf.Vec3f(0, 0, 0))
            
            self.road_top_z = 0

            print(f"Model loaded at {prim_path} with scale factor {self.road_scale_factor}, rotation {rotation}, and collision enabled.")


        asyncio.ensure_future(setup_physics())

    async def load_model(self, class_name, initial_position=(0, 0, 0), instance_id=None):
        async with self.async_position_lock:  # Using async lock context manager
            try:
                start_time = time.time()

                if instance_id is None:
                    instance_id = random.randint(1000, 9999)
                prim_path = f"/World/{class_name}_{instance_id}"
                
                model_file_path = self.MODEL_PATHS.get(class_name.lower())
                print('model_file_path:',model_file_path)

                stage = omni.usd.get_context().get_stage()

                prim = stage.GetPrimAtPath(prim_path)
                if not prim.IsValid():
                    #await asyncio.sleep(0.01)
                    prim = stage.DefinePrim(prim_path, "Xform")
                    prim.GetReferences().AddReference(model_file_path)
                
                xformable = UsdGeom.Xformable(prim)

                
                xformable.ClearXformOpOrder()

                xformable.AddScaleOp().Set(Gf.Vec3f(self.model_scale_factor, self.model_scale_factor, self.model_scale_factor))

                xformable.AddTranslateOp().Set(Gf.Vec3d(initial_position[0], initial_position[1], 0.15))
                xformable.AddRotateXYZOp().Set(Gf.Vec3f(0, 0, 0))
                
                
                self.model_states[f"{class_name}_{instance_id}"] = 'ready'
                self.model_last_seen[f"{class_name}_{instance_id}"] = time.time()
                load_duration = time.time() - start_time
                self.load_times.append(load_duration)

                #print(f"Model {class_name} loaded at {prim_path} with initial position {initial_position} in {load_duration:.5f} seconds (including communication time)")
            except Exception as e:
                carb.log_error(f"Error loading model {class_name}: {str(e)}")

    # async def load_model(self, class_name, initial_position=(0, 0, 0), instance_id=None):
    #     async with self.async_position_lock:  # Using async lock context manager
    #         try:
    #             start_time = time.time()

    #             if instance_id is None:
    #                 instance_id = random.randint(1000, 9999)
    #             prim_path = f"/World/{class_name}_{instance_id}"

    #             model_file_path = self.MODEL_PATHS.get(class_name.lower())
    #             print("model_file_path:", model_file_path)

    #             stage = omni.usd.get_context().get_stage()

    #             # 获取 /World/car_xxx 这个Prim，如果不存在则创建
    #             prim = stage.GetPrimAtPath(prim_path)
    #             if not prim.IsValid():
    #                 prim = stage.DefinePrim(prim_path, "Xform")
    #                 prim.GetReferences().AddReference(model_file_path)

    #             xformable = UsdGeom.Xformable(prim)

    #             # 不要清空，保留已经存在的xformOp（包括pivot）
    #             ops = xformable.GetOrderedXformOps()

    #             # 准备记录可能存在的三个基本Op
    #             scale_op = None
    #             rotate_op = None
    #             translate_op = None

    #             # 遍历已存在的操作，看看有没有scale/rotate/translate
    #             for op in ops:
    #                 op_type = op.GetOpType()
    #                 if op_type == UsdGeom.XformOp.TypeTranslate:
    #                     translate_op = op
    #                 elif op_type == UsdGeom.XformOp.TypeRotateXYZ:
    #                     rotate_op = op
    #                 elif op_type == UsdGeom.XformOp.TypeScale:
    #                     scale_op = op
                    


    #             if translate_op is None:
    #                 translate_op = xformable.AddTranslateOp()
    #             # 把Z固定为0.15，仅示例
    #             translate_op.Set(Gf.Vec3d(initial_position[0],
    #                                     initial_position[1],
    #                                     0.15))
    #             if rotate_op is None:
    #                 rotate_op = xformable.AddRotateXYZOp()
    #             # 这里设为(0,0,0)仅做示例，实际可自定义初始旋转
    #             rotate_op.Set(Gf.Vec3f(0.0, 0.0, 0.0))
    #             # 如果没找到scale，则添加
    #             if scale_op is None:
    #                 scale_op = xformable.AddScaleOp()
    #             scale_op.Set(Gf.Vec3f(self.model_scale_factor,
    #                                 self.model_scale_factor,
    #                                 self.model_scale_factor))

    #             # 如果没找到rotateXYZ，则添加
                

    #             # 如果没找到translate，则添加
                

    #             # -------------------------------------------------------------------
    #             # 以上流程只修改了scale/rotate/translate
    #             # pivotOp若已存在，则会被保留，不会被覆盖或移除
    #             # -------------------------------------------------------------------

    #             self.model_states[f"{class_name}_{instance_id}"] = "ready"
    #             self.model_last_seen[f"{class_name}_{instance_id}"] = time.time()
    #             load_duration = time.time() - start_time
    #             self.load_times.append(load_duration)

    #         except Exception as e:
    #             carb.log_error(f"Error loading model {class_name}: {str(e)}")
 

    


    def load_road(self, class_name='Road', initial_position=(0, 0, 0)):
        rotation = (90, 0, 70)
        prim_path = "/World/Road"

        model_file_path = self.MODEL_PATHS.get(class_name.lower())
        if model_file_path is None:
            carb.log_error(f"未找到类名 {class_name} 的模型文件路径")
            return

        print('model_file_path:', model_file_path)

        stage = omni.usd.get_context().get_stage()

        prim = stage.GetPrimAtPath(prim_path)
        if not prim.IsValid():
            prim = stage.DefinePrim(prim_path, "Xform")
            prim.GetReferences().AddReference(model_file_path)

        xformable = UsdGeom.Xformable(prim)

        # 缩放操作
        scale_op = next((op for op in xformable.GetOrderedXformOps() if op.GetOpType() == UsdGeom.XformOp.TypeScale), None)
        if scale_op is None:
            scale_op = xformable.AddScaleOp()
        scale_op.Set(Gf.Vec3f(self.road_scale_factor, self.road_scale_factor, self.road_scale_factor))

        # 平移操作
        translate_op = next((op for op in xformable.GetOrderedXformOps() if op.GetOpType() == UsdGeom.XformOp.TypeTranslate), None)
        if translate_op is None:
            translate_op = xformable.AddTranslateOp()
        translate_op.Set(Gf.Vec3d(initial_position[0], initial_position[1], 0.15))

        # 旋转操作
        rotate_xyz_op = next((op for op in xformable.GetOrderedXformOps() if op.GetOpType() == UsdGeom.XformOp.TypeRotateXYZ), None)
        if rotate_xyz_op is None:
            rotate_xyz_op = xformable.AddRotateXYZOp()
        rotate_xyz_op.Set(Gf.Vec3f(rotation[0], rotation[1], rotation[2]))




    def on_startup(self, ext_id):
        self._ext_id = ext_id
        self.image_width = 1960
        self.image_height = 1080
        self.model_states = {}
        self.async_position_lock = asyncio.Lock()
        self.main_loop = asyncio.get_event_loop()
        self.update_queues = defaultdict(asyncio.Queue)
        self.main_loop.create_task(self.init_server())
        #self.load_environments()
        self.load_road(initial_position=(0, 0, 0))

    def on_shutdown(self):
        
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self.cleanup_server())

        # 删除加载的road模型
        road_prim_path = "/World/Road"
        stage = omni.usd.get_context().get_stage()
        road_prim = stage.GetPrimAtPath(road_prim_path)
        if road_prim:
            stage.RemovePrim(road_prim_path)
            carb.log_info(f"Environment model at {road_prim_path} has been removed.")

        for class_name in self.model_states.keys():
            prim_path = f"/World/{class_name}"
            stage = omni.usd.get_context().get_stage()
            prim = stage.GetPrimAtPath(prim_path)
            if prim:
                stage.RemovePrim(prim_path)
                message = f"Model at {prim_path} has been removed."
                carb.log_info(message)

        
        total_time = self.load_times + self.move_times
        avg_time = (sum(total_time) / len(total_time)*1000) if total_time else 0
        print(f"Average time: {avg_time:.5f} ms")
        
        


    async def init_server(self):
        app = web.Application(client_max_size=1048576)#1024**3
        app.add_routes([web.post('/endpoint', self.handle_request)])

        self.runner = web.AppRunner(app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, '0.0.0.0', self.port)
        await self.site.start()


    async def cleanup_server(self):
        
        if hasattr(self, 'runner') and self.runner:
            try:
                
                await self.site.stop()
                await self.runner.cleanup()
                carb.log_info("Server has been cleaned up.")
            except Exception as e:
                carb.log_error(f"Error during runner cleanup: {e}")
            finally:
                self.runner = None
                self.site = None

    async def handle_request(self, request):
        try:
            data = await request.json()
            
            current_time = datetime.now(timezone.utc).timestamp()

            asyncio.create_task(self.process_data(data, current_time))

            return web.Response(text="OK", headers={"Connection": "keep-alive"})
        except Exception as e:
            carb.log_error(f"Exception occurred while handling request: {e}")
            return web.Response(status=400, text="Invalid request format", headers={"Connection": "keep-alive"})

    async def process_data(self, data, current_time):
        instance_counter = defaultdict(int)
        positions_to_update = []

        for item in data:
            class_name = item['class_name'].replace('-', '_')
            
            bbox = item['bbox']

            x_center = (bbox[0] + bbox[2]) / 2
            y_center = (bbox[1] + bbox[3]) / 2

            yolo_position = (x_center, y_center)
            target_position = self.bbox_to_position(yolo_position)

            instance_counter[class_name] += 1
            instance_id = instance_counter[class_name]
            unique_class_name = f"{class_name}_{instance_id}"

            if target_position and isinstance(target_position, (list, tuple)) and len(target_position) == 3:
                if unique_class_name not in self.model_states:
                    self.model_states[unique_class_name] = 'loading'
                    try:
                        
                        await self.load_model(class_name, initial_position=target_position, instance_id=instance_id)
                        await self.process_queued_updates(unique_class_name)
                    except Exception as e:
                        carb.log_error(f"Error loading model for {unique_class_name}: {str(e)}")
                        self.model_states.pop(unique_class_name, None)
                elif self.model_states[unique_class_name] == 'loading':
                    await self.update_queues[unique_class_name].put(target_position)
                elif self.model_states[unique_class_name] == 'ready':
                    positions_to_update.append({
                    'class_name': unique_class_name,
                    'coords': target_position
                    })                 
                    #print(f"Model {unique_class_name} moved in {move_duration:.5f} seconds (including communication time)")
                self.model_last_seen[unique_class_name] = current_time
            else:
                carb.log_error("Invalid target position received.")

        if positions_to_update:
            start_move_time = time.time()
            await self.update_objects_positions(positions_to_update)
            move_duration = time.time() - start_move_time
            self.move_times.append(move_duration)
            

        # Schedule removal for models not updated
        for model_name, last_seen in self.model_last_seen.items():
            if current_time - last_seen > 0.04 and model_name in self.model_states:
                if model_name not in self.model_removal_tasks:
                    self.model_removal_tasks[model_name] = asyncio.create_task(self.remove_model(model_name))


    async def remove_model(self, model_name):
        try:
            async with self.async_position_lock:
                stage = omni.usd.get_context().get_stage()
                prim_path = f"/World/{model_name}"
                prim = stage.GetPrimAtPath(prim_path)
                if prim and model_name in self.model_states:
                    stage.RemovePrim(prim_path)
                    del self.model_states[model_name]
                    del self.model_last_seen[model_name]
                    
        except Exception as e:
            carb.log_error(f"Error removing model {model_name}: {e}")
        finally:
            if model_name in self.model_removal_tasks:
                del self.model_removal_tasks[model_name]

    async def process_queued_updates(self, class_name):

        positions_to_update = []

        while not self.update_queues[class_name].empty():
            position = await self.update_queues[class_name].get()
            positions_to_update.append({
                'class_name': class_name,
                'coords': position
            })

        if positions_to_update:
            await self.update_objects_positions(positions_to_update)

        del self.update_queues[class_name]


    def get_drone_current_position(self):
        
        elapsed_time = time.time() - self.start_time
        current_x = self.drone_initial_position[0] + self.drone_speed[0] * elapsed_time
        current_y = self.drone_initial_position[1] + self.drone_speed[1] * elapsed_time
        current_z = self.drone_initial_position[2] + self.drone_speed[2] * elapsed_time
        return (current_x, current_y, current_z)

 
    def bbox_to_position(self, yolo_position):
        x, y = yolo_position
        drone_current_position = self.get_drone_current_position()
        drone_x, drone_y, drone_z = drone_current_position
        x = x
        y = self.image_height - y
        
          
        # sx= ((x/40))**1
        # sy = ((y/6))**1
        # sx = (np.exp((x/1400)*math.e))**1
        # sy = (np.exp((y/620)*math.e))**1.6
        sx = (np.exp(((x+100)/1500)*math.e))**1
        sy = (np.exp(((y+100)/700)*math.e))**1.6
   
        
        scaling_factor = 0.0005

        mapped_x = x * scaling_factor * sx + 0
        mapped_y = y * scaling_factor * sy + 0

        ground_level = 0.15
        mapped_z = ground_level

        return (mapped_x, mapped_y, mapped_z)  


    async def update_objects_positions(self, positions):
        async with self.async_position_lock:  # 锁定避免并发写入问题
            stage = omni.usd.get_context().get_stage()
            for position in positions:
                prim_path = f"/World/{position['class_name']}"
                
                prim = stage.GetPrimAtPath(prim_path)

                new_pos = position['coords']

                
                #################
                prev_pos = self.model_positions.get(position['class_name'], None)

                self.model_positions[position['class_name']] = new_pos

                if prev_pos is None:
                    continue
                
                dx = new_pos[0] - prev_pos[0]
                dy = new_pos[1] - prev_pos[1]
                
                move_distance_sq = dx*dx + dy*dy
                if move_distance_sq < 1e-6:
                    continue
                
                angle_degrees = math.degrees(math.atan2(dy, dx))
                ############################
                
                translate_attr = prim.GetAttribute("xformOp:translate")
                if translate_attr:
                    translate_attr.Set(new_pos)

                rotate_attr = prim.GetAttribute("xformOp:rotateXYZ")
                if rotate_attr:
                    rotate_attr.Set(Gf.Vec3f(0.0, 0.0, angle_degrees))      #angle_degrees

                


                #xformable.AddRotateXYZOp().Set(Gf.Vec3f(0.0, 0.0, angle_degrees))
                
                # prev_pos = self.model_positions.get(position['class_name'], None)
                # self.model_positions[position['class_name']] = new_pos

                # if prev_pos is None:
                #     continue
                
                # dx = new_pos[0] - prev_pos[0]
                # dy = new_pos[1] - prev_pos[1]
                
                # move_distance_sq = dx*dx + dy*dy
                # if move_distance_sq < 1e-6:
                #     continue
                
                # angle_degrees = math.degrees(math.atan2(dy, dx))
                
                # rotate_attr = prim.GetAttribute("xformOp:rotateXYZ")
                # print(rotate_attr)
                # if rotate_attr:
                #     rotate_attr.Set(Gf.Vec3f(0.0, 0.0, angle_degrees))

                # translate_attr = prim.GetAttribute("xformOp:translate")
                # if translate_attr:
                #     translate_attr.Set(position['coords'])


                

# import asyncio
# from aiohttp import web
# import omni.ext
# import carb
# import sys
# import omni
# from pxr import Usd, Gf, UsdGeom, UsdPhysics  
# import random
# from collections import defaultdict
# import time
# from datetime import datetime, timezone
# import math
# import numpy as np
# import gzip
# import json


# class ServerExtension(omni.ext.IExt):

#     MODEL_PATHS = {
#         "car": "D:/Work/Omniverse/projects/models/model-angle/xor1.usda",
#         "black_car": "D:/Work/Omniverse/projects/models/black_car.usda",
#         "white_car": "D:/Work/Omniverse/projects/models/white_car.usda",
#         "white_suv": "D:/Work/Omniverse/projects/models/white_suv.usda",
#         "white_van": "D:/Work/Omniverse/projects/models/black_car.usda",
#         "red_car": "D:/Work/Omniverse/projects/models/red_car.usda",
#         "road": "D:/Work/Omniverse/projects/models/road.usda",
#         "motorcycle": "D:/Work/Omniverse/projects/models/black_motorcycle.usdz"
#     }

#     ENV_PATHS = {
#         "Road": "D:/Work/Omniverse/projects/models/road.usda"
#     }

#     def __init__(self):
#         super().__init__()  # Call the base class constructor
#         self.model_last_seen = {}
#         self.model_removal_tasks = {}
#         self.main_loop = None
#         self.port = 40000

#         self.road_scale_factor = 0.2
#         self.model_scale_factor = 25

#         self.MIN_MOVE_THRESHOLD = 2

#         self.drone_initial_position = (0.0, 0.0, 10.0)  
#         self.drone_speed = (0.2, 0.5, 0.0)  #(0.5, 0.0, 0.0)  
#         self.start_time = time.time()
#         self.fov = 90

#         self.load_times = []
#         self.move_times = []
#         self.communication_times = []

#         self.model_positions = {}

#     def apply_collision_to_meshes(self, prim):
#         if prim.GetTypeName() == 'Mesh':
#             UsdPhysics.CollisionAPI.Apply(prim)
#         for child in prim.GetChildren():
#             self.apply_collision_to_meshes(child)

#     def load_environments(self):
#         stage = omni.usd.get_context().get_stage()
#         env_path = self.ENV_PATHS["road"]
#         prim_path = "/World/Road"
        
#         rotation = (0, 0, 70)

        
#         prim = stage.DefinePrim(prim_path, "Xform")
        
#         prim.GetReferences().AddReference(env_path)

#         xformable = UsdGeom.Xformable(prim)
#         xformable.AddScaleOp().Set(Gf.Vec3f(self.road_scale_factor, self.road_scale_factor, self.road_scale_factor))
#         xformable.AddRotateXYZOp().Set(Gf.Vec3f(rotation[0], rotation[1], rotation[2]))

#         async def setup_physics():

#             await omni.kit.app.get_app().next_update_async()
#             self.apply_collision_to_meshes(prim)

#             xformable.AddTranslateOp().Set(Gf.Vec3f(0, 0, 0))
            
#             self.road_top_z = 0

#             print(f"Model loaded at {prim_path} with scale factor {self.road_scale_factor}, rotation {rotation}, and collision enabled.")


#         asyncio.ensure_future(setup_physics())

#     async def load_model(self, class_name, initial_position=(0, 0, 0), instance_id=None):
#         async with self.async_position_lock:  # Using async lock context manager
#             try:
#                 start_time = time.time()

#                 if instance_id is None:
#                     instance_id = random.randint(1000, 9999)
#                 prim_path = f"/World/{class_name}_{instance_id}"
                
#                 model_file_path = self.MODEL_PATHS.get(class_name.lower())
#                 print('model_file_path:',model_file_path)

#                 stage = omni.usd.get_context().get_stage()

#                 prim = stage.GetPrimAtPath(prim_path)
#                 if not prim.IsValid():
#                     #await asyncio.sleep(0.01)
#                     prim = stage.DefinePrim(prim_path, "Xform")
#                     prim.GetReferences().AddReference(model_file_path)
                


#                 xformable = UsdGeom.Xformable(prim)
                
#                 xformable.ClearXformOpOrder()
                
#                 xformable.AddScaleOp().Set(Gf.Vec3f(self.model_scale_factor, self.model_scale_factor, self.model_scale_factor))

#                 xformable.AddTranslateOp().Set(Gf.Vec3d(initial_position[0], initial_position[1], 0.15))
#                 xformable.AddRotateXYZOp().Set(Gf.Vec3f(0, 0, 0))
                
#                 # xformable.AddScaleOp().Set(Gf.Vec3f(self.model_scale_factor, self.model_scale_factor, self.model_scale_factor))


#                 # translate = Gf.Vec3d(initial_position[0], initial_position[1], 0.15)
#                 # xformable.AddTranslateOp().Set(translate)

#                 self.model_states[f"{class_name}_{instance_id}"] = 'ready'
#                 self.model_last_seen[f"{class_name}_{instance_id}"] = time.time()
#                 load_duration = time.time() - start_time
#                 self.load_times.append(load_duration)

#                 #print(f"Model {class_name} loaded at {prim_path} with initial position {initial_position} in {load_duration:.5f} seconds (including communication time)")
#             except Exception as e:
#                 carb.log_error(f"Error loading model {class_name}: {str(e)}")

#     def load_road(self, class_name='Road', initial_position=(0, 0, 0)):
#         rotation = (90, 0, 70)
#         prim_path = "/World/Road"

#         model_file_path = self.MODEL_PATHS.get(class_name.lower())
#         if model_file_path is None:
#             carb.log_error(f"未找到类名 {class_name} 的模型文件路径")
#             return

#         print('model_file_path:', model_file_path)

#         stage = omni.usd.get_context().get_stage()

#         prim = stage.GetPrimAtPath(prim_path)
#         if not prim.IsValid():
#             prim = stage.DefinePrim(prim_path, "Xform")
#             prim.GetReferences().AddReference(model_file_path)

#         xformable = UsdGeom.Xformable(prim)

#         # 缩放操作
#         scale_op = next((op for op in xformable.GetOrderedXformOps() if op.GetOpType() == UsdGeom.XformOp.TypeScale), None)
#         if scale_op is None:
#             scale_op = xformable.AddScaleOp()
#         scale_op.Set(Gf.Vec3f(self.road_scale_factor, self.road_scale_factor, self.road_scale_factor))

#         # 平移操作
#         translate_op = next((op for op in xformable.GetOrderedXformOps() if op.GetOpType() == UsdGeom.XformOp.TypeTranslate), None)
#         if translate_op is None:
#             translate_op = xformable.AddTranslateOp()
#         translate_op.Set(Gf.Vec3d(initial_position[0], initial_position[1], 0.15))

#         # 旋转操作
#         rotate_xyz_op = next((op for op in xformable.GetOrderedXformOps() if op.GetOpType() == UsdGeom.XformOp.TypeRotateXYZ), None)
#         if rotate_xyz_op is None:
#             rotate_xyz_op = xformable.AddRotateXYZOp()
#         rotate_xyz_op.Set(Gf.Vec3f(rotation[0], rotation[1], rotation[2]))




#     def on_startup(self, ext_id):
#         self._ext_id = ext_id
#         self.image_width = 1960
#         self.image_height = 1080
#         self.model_states = {}
#         self.async_position_lock = asyncio.Lock()
#         self.main_loop = asyncio.get_event_loop()
#         self.update_queues = defaultdict(asyncio.Queue)
#         self.main_loop.create_task(self.init_server())
#         #self.load_environments()
#         self.load_road(initial_position=(0, 0, 0))

#     def on_shutdown(self):
        
#         loop = asyncio.get_event_loop()
#         loop.run_until_complete(self.cleanup_server())

#         # 删除加载的road模型
#         road_prim_path = "/World/Road"
#         stage = omni.usd.get_context().get_stage()
#         road_prim = stage.GetPrimAtPath(road_prim_path)
#         if road_prim:
#             stage.RemovePrim(road_prim_path)
#             carb.log_info(f"Environment model at {road_prim_path} has been removed.")

#         for class_name in self.model_states.keys():
#             prim_path = f"/World/{class_name}"
#             stage = omni.usd.get_context().get_stage()
#             prim = stage.GetPrimAtPath(prim_path)
#             if prim:
#                 stage.RemovePrim(prim_path)
#                 message = f"Model at {prim_path} has been removed."
#                 carb.log_info(message)

        
#         total_time = self.load_times + self.move_times
#         avg_time = (sum(total_time) / len(total_time)*1000) if total_time else 0
#         print(f"Average time: {avg_time:.5f} ms")
        
        


#     async def init_server(self):
#         app = web.Application(client_max_size=1048576)#1024**3
#         app.add_routes([web.post('/endpoint', self.handle_request)])

#         self.runner = web.AppRunner(app)
#         await self.runner.setup()
#         self.site = web.TCPSite(self.runner, '0.0.0.0', self.port)
#         await self.site.start()


#     async def cleanup_server(self):
        
#         if hasattr(self, 'runner') and self.runner:
#             try:
                
#                 await self.site.stop()
#                 await self.runner.cleanup()
#                 carb.log_info("Server has been cleaned up.")
#             except Exception as e:
#                 carb.log_error(f"Error during runner cleanup: {e}")
#             finally:
#                 self.runner = None
#                 self.site = None

#     async def handle_request(self, request):
#         try:
#             data = await request.json()
            
#             current_time = datetime.now(timezone.utc).timestamp()

#             asyncio.create_task(self.process_data(data, current_time))

#             return web.Response(text="OK", headers={"Connection": "keep-alive"})
#         except Exception as e:
#             carb.log_error(f"Exception occurred while handling request: {e}")
#             return web.Response(status=400, text="Invalid request format", headers={"Connection": "keep-alive"})

#     async def process_data(self, data, current_time):
#         instance_counter = defaultdict(int)
#         positions_to_update = []

#         for item in data:
#             class_name = item['class_name'].replace('-', '_')
            
#             bbox = item['bbox']

#             x_center = (bbox[0] + bbox[2]) / 2
#             y_center = (bbox[1] + bbox[3]) / 2

#             yolo_position = (x_center, y_center)
#             target_position = self.bbox_to_position(yolo_position)

#             instance_counter[class_name] += 1
#             instance_id = instance_counter[class_name]
#             unique_class_name = f"{class_name}_{instance_id}"

#             if target_position and isinstance(target_position, (list, tuple)) and len(target_position) == 3:
#                 if unique_class_name not in self.model_states:
#                     self.model_states[unique_class_name] = 'loading'
#                     try:
                        
#                         await self.load_model(class_name, initial_position=target_position, instance_id=instance_id)
#                         await self.process_queued_updates(unique_class_name)
#                     except Exception as e:
#                         carb.log_error(f"Error loading model for {unique_class_name}: {str(e)}")
#                         self.model_states.pop(unique_class_name, None)
#                 elif self.model_states[unique_class_name] == 'loading':
#                     await self.update_queues[unique_class_name].put(target_position)
#                 elif self.model_states[unique_class_name] == 'ready':
#                     positions_to_update.append({
#                     'class_name': unique_class_name,
#                     'coords': target_position
#                     })                 
#                     #print(f"Model {unique_class_name} moved in {move_duration:.5f} seconds (including communication time)")
#                 self.model_last_seen[unique_class_name] = current_time
#             else:
#                 carb.log_error("Invalid target position received.")

#         if positions_to_update:
#             start_move_time = time.time()
#             await self.update_objects_positions(positions_to_update)
#             move_duration = time.time() - start_move_time
#             self.move_times.append(move_duration)
            

#         # Schedule removal for models not updated
#         for model_name, last_seen in self.model_last_seen.items():
#             if current_time - last_seen > 0.04 and model_name in self.model_states:
#                 if model_name not in self.model_removal_tasks:
#                     self.model_removal_tasks[model_name] = asyncio.create_task(self.remove_model(model_name))


#     async def remove_model(self, model_name):
#         try:
#             async with self.async_position_lock:
#                 stage = omni.usd.get_context().get_stage()
#                 prim_path = f"/World/{model_name}"
#                 prim = stage.GetPrimAtPath(prim_path)
#                 if prim and model_name in self.model_states:
#                     stage.RemovePrim(prim_path)
#                     del self.model_states[model_name]
#                     del self.model_last_seen[model_name]
                    
#         except Exception as e:
#             carb.log_error(f"Error removing model {model_name}: {e}")
#         finally:
#             if model_name in self.model_removal_tasks:
#                 del self.model_removal_tasks[model_name]

#     async def process_queued_updates(self, class_name):

#         positions_to_update = []

#         while not self.update_queues[class_name].empty():
#             position = await self.update_queues[class_name].get()
#             positions_to_update.append({
#                 'class_name': class_name,
#                 'coords': position
#             })

#         if positions_to_update:
#             await self.update_objects_positions(positions_to_update)

#         del self.update_queues[class_name]


#     def get_drone_current_position(self):
        
#         elapsed_time = time.time() - self.start_time
#         current_x = self.drone_initial_position[0] + self.drone_speed[0] * elapsed_time
#         current_y = self.drone_initial_position[1] + self.drone_speed[1] * elapsed_time
#         current_z = self.drone_initial_position[2] + self.drone_speed[2] * elapsed_time
#         return (current_x, current_y, current_z)

 
#     def bbox_to_position(self, yolo_position):
#         x, y = yolo_position
#         drone_current_position = self.get_drone_current_position()
#         drone_x, drone_y, drone_z = drone_current_position
#         x = x
#         y = self.image_height - y
        
          
#         # sx= ((x/40))**1
#         # sy = ((y/6))**1
#         # sx = (np.exp((x/1400)*math.e))**1
#         # sy = (np.exp((y/620)*math.e))**1.6
#         sx = (np.exp(((x+100)/1500)*math.e))**1
#         sy = (np.exp(((y+100)/700)*math.e))**1.6
   
        
#         scaling_factor = 0.0005

#         mapped_x = x * scaling_factor * sx + 0
#         mapped_y = y * scaling_factor * sy + 0

#         ground_level = 0.15
#         mapped_z = ground_level

#         return (mapped_x, mapped_y, mapped_z)  


#     async def update_objects_positions(self, positions):
#         async with self.async_position_lock:  # 锁定避免并发写入问题
#             stage = omni.usd.get_context().get_stage()
#             for position in positions:
#                 prim_path = f"/World/{position['class_name']}"
#                 print(prim_path)
#                 prim = stage.GetPrimAtPath(prim_path)

#                 new_pos = position['coords']

#                 translate_attr = prim.GetAttribute("xformOp:translate")
#                 if translate_attr:
#                     translate_attr.Set(position['coords'])


#                 # prev_pos = self.model_positions.get(position['class_name'], None)
#                 # self.model_positions[position['class_name']] = new_pos

#                 # if prev_pos is None:
#                 #     continue
                
#                 # dx = new_pos[0] - prev_pos[0]
#                 # dy = new_pos[1] - prev_pos[1]
                
#                 # move_distance_sq = dx*dx + dy*dy
#                 # if move_distance_sq < 1e-6:
#                 #     continue
                
#                 # angle_degrees = math.degrees(math.atan2(dy, dx))
#                 # print(angle_degrees)
#                 # rotate_attr = prim.GetAttribute("xformOp:rotateXYZ")
#                 # if rotate_attr:
#                 #     rotate_attr.Set(Gf.Vec3f(0.0, 0.0, angle_degrees))






