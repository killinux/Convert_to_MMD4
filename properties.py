import bpy

from . import presets

_registered_props = []

# Single source of truth lives in presets.py. The finger first-joint props get
# the finger auto-fill callback; the remaining left/right slots get the
# symmetric auto-fill callback. Deriving both here keeps them from drifting out
# of sync with _left_right_mapping / _finger_bone_props.
_finger_first_bones = [chain[0] for chain in presets._finger_bone_props]
_symmetric_bone_props = [
    k for k in presets._left_right_mapping if k not in _finger_first_bones
]


def _make_fill_callback(p_name, fill_fn, pass_mode=False):
    """Build a StringProperty `update` callback that auto-fills related slots."""
    def callback(self, context):
        obj = context.active_object
        if obj and obj.type == 'ARMATURE':
            if pass_mode:
                fill_fn(context.scene, obj, p_name, context.mode)
            else:
                fill_fn(context.scene, obj, p_name)
    return callback


def register_properties(properties_dict):
    """使用字典动态注册属性。

    对于手指的第一节指骨和其他对称骨骼，会自动添加 update 回调以支持自动填充功能。
    """
    global _registered_props
    for prop_name, prop_value in properties_dict.items():
        _registered_props.append(prop_name)
        if prop_name in _finger_first_bones:
            update = _make_fill_callback(prop_name, presets.auto_fill_finger_bones)
        elif prop_name in _symmetric_bone_props:
            update = _make_fill_callback(prop_name, presets.try_fill_symmetric_bones, pass_mode=True)
        else:
            update = None
        setattr(bpy.types.Scene, prop_name,
                bpy.props.StringProperty(default=prop_value, update=update))


def unregister_properties(properties_list):
    """使用属性名列表动态注销属性。"""
    for prop_name in properties_list:
        if hasattr(bpy.types.Scene, prop_name):
            delattr(bpy.types.Scene, prop_name)


def get_registered_props():
    """获取所有已注册的属性名称列表。"""
    return _registered_props.copy()
