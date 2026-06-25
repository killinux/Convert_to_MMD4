from math import radians, log10, ceil
import bpy
DEFAULT_ROLL_VALUES = {
    "全ての親": 0.0, "センター": 0.0, "グルーブ": 0.0, "腰": 0.0, 
    "上半身": 0.0,"上半身2": 0.0, "上半身3": 0.0, "上半身4": 0.0, "上半身5": 0.0, "首": 0.0, "頭": 0.0,
    "下半身": 0.0, "左足": 0.0, "右足": 0.0,"左ひざ": 0.0, "右ひざ": 0.0, "左足首": 0.0, "右足首": 0.0, "左足先EX": 0.0,"右足先EX": 0.0, 
    "左腕": 45.0, "左ひじ": 45.0, "左手首": 45.0,
    "右腕": 135.0, "右ひじ": 135.0, "右手首": 135.0,
    "左肩": 0.0, "右肩": 180.0
}

def resolve_armature(operator, context, fallback=False):
    """Resolve the armature an operator should act on.

    Returns (armature, None) on success, or (None, {'CANCELLED'}) after the
    operator reports an error. The active object is used whenever it is an
    armature (matching every operator's old `obj.type != 'ARMATURE'` guard).
    With fallback=True, falls back to the scene's main non-backup armature when
    the active object isn't one.
    """
    obj = context.active_object
    if obj and obj.type == 'ARMATURE':
        return obj, None
    if fallback:
        from .convert.weights.common import find_main_armature
        arm = find_main_armature()
        if arm:
            return arm, None
        operator.report({'ERROR'}, "未找到骨架")
    else:
        operator.report({'ERROR'}, "未选择骨架对象")
    return None, {'CANCELLED'}


def make_armature_backup(obj):
    """Create a hidden, render-disabled backup copy of an armature object.

    Returns the new backup object (the caller decides how to report it).
    """
    backup_data = obj.data.copy()
    backup_data.name = f"{obj.data.name}_backup"
    backup_obj = bpy.data.objects.new(f"{obj.name}_backup", backup_data)
    bpy.context.collection.objects.link(backup_obj)
    backup_obj.matrix_world = obj.matrix_world
    backup_obj.hide_viewport = True
    backup_obj.hide_render = True
    return backup_obj


def create_or_update_bone(edit_bones, name, head_position, tail_position, use_connect=False, parent_name=None, use_deform=True):
    bone = edit_bones.get(name) or edit_bones.new(name)
    bone.head = head_position
    bone.tail = tail_position
    bone.use_connect = use_connect
    bone.parent = edit_bones.get(parent_name) if parent_name else None
    bone.use_deform = use_deform
    return bone


def set_roll_values(edit_bones, bone_roll_mapping):
    for bone_name, roll_value in bone_roll_mapping.items():
        if bone_name in edit_bones:
            edit_bones[bone_name].roll = radians(roll_value)


def apply_armature_transforms(context, armature_obj=None):
    """自动应用骨架和网格对象的变换"""
    try:
        # 确保在对象模式
        if bpy.context.object and bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        
        # 获取骨架对象
        armature = armature_obj or context.active_object
        if not armature or armature.type != 'ARMATURE':
            print("未找到骨架对象")
            return False

        # 选择骨架层级并应用变换
        bpy.ops.object.select_all(action='DESELECT')
        armature.select_set(True)
        bpy.context.view_layer.objects.active = armature
        bpy.ops.object.select_hierarchy(direction='CHILD', extend=True)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        
        # 选择回骨架
        bpy.ops.object.select_all(action='DESELECT')
        armature.select_set(True)
        bpy.context.view_layer.objects.active = armature
        
        return True

    except Exception as e:
        print(f"应用变换时出错: {str(e)}")
        return False


def calculate_skeleton_height(edit_bones):
    """计算骨架高度
    
    Args:
        edit_bones: 编辑模式下的骨骼集合
        
    Returns:
        float: 骨架高度
    """
    min_z = float('inf')
    max_z = -float('inf')
    for bone in edit_bones:
        min_z = min(min_z, bone.head.z, bone.tail.z)
        max_z = max(max_z, bone.head.z, bone.tail.z)
    return max_z - min_z


def calculate_bone_length(edit_bones):
    """计算骨架高度并返回八分之一骨架高度作为bone_length"""
    # 获取骨架高度
    skeleton_height = calculate_skeleton_height(edit_bones)
    # 定义八分之一骨架高度
    bone_length = skeleton_height * 0.125
    return bone_length


def check_and_scale_skeleton(obj):
    """检测骨架高度并自动缩放
    
    Args:
        obj: 骨架对象
        
    Returns:
        tuple: (是否进行了缩放, 缩放因子, 原始高度)
    """
    # 切换到对象模式应用当前旋转
    bpy.ops.object.mode_set(mode='OBJECT')
    # 应用当前旋转
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    
    # 切换到编辑模式
    bpy.ops.object.mode_set(mode='EDIT')
    edit_bones = obj.data.edit_bones
    
    # 获取骨架高度
    skeleton_height = calculate_skeleton_height(edit_bones)
    
    scale_factor = 1.0
    scaled = False

    # 检查高度并计算缩放因子
    if skeleton_height > 10:
        # 计算缩放因子：10m→0.1，100m→0.01，类推
        scale_factor = 10 ** -ceil(log10(skeleton_height / 10))
        scaled = True

        # 切换到对象模式
        bpy.ops.object.mode_set(mode='OBJECT')
        # 重置缩放
        obj.scale = (1.0, 1.0, 1.0)
        # 缩放
        obj.scale *= scale_factor
        # 清除父级
        obj.parent = None
        # 使用apply_armature_transforms应用变换

        context = bpy.context
        apply_armature_transforms(context, obj)

    return scaled, scale_factor, skeleton_height