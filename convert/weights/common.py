"""Shared weight/geometry helpers for the conversion engine.

Centralises the small operations that the old code repeated inline in ~8
places (find the meshes skinned to an armature, read a vertex's weight in a
group, project a vertex onto a bone axis). Having one definition each keeps
the weight modules short and makes the *reuse vs. split* split (req 1) easy to
read: every weight module imports these and only adds its own policy.
"""

import bpy


# Vertex-group weights at or below this are treated as "no real influence"
# (used when deciding whether a bone still carries weight worth transferring).
WEIGHT_EPS = 1e-3


def find_main_armature():
    """Return the active non-backup armature in the scene, or None.

    Several operators can be invoked with a mesh (or nothing) active; they all
    need the real armature. One definition instead of the copy in every file.
    """
    obj = bpy.context.active_object
    if obj and obj.type == 'ARMATURE' and 'backup' not in obj.name.lower():
        return obj
    return next((o for o in bpy.data.objects
                 if o.type == 'ARMATURE' and 'backup' not in o.name.lower()), None)


def skinned_meshes(arm):
    """Meshes that have an ARMATURE modifier bound to `arm`.

    This is the canonical "which meshes carry this rig's weights" query used
    everywhere. (Matches the old `any(mod.type=='ARMATURE' and mod.object==arm)`
    idiom; a couple of old call-sites also accepted `mesh.parent == arm`, but
    every converted mesh has the modifier, so the modifier test is sufficient
    and unambiguous.)
    """
    out = []
    for m in bpy.data.objects:
        if m.type != 'MESH':
            continue
        if any(md.type == 'ARMATURE' and md.object == arm for md in m.modifiers):
            out.append(m)
    return out


def vgroup_weight(vertex, group_index):
    """Weight of `vertex` in the vertex group with index `group_index` (0 if none)."""
    for g in vertex.groups:
        if g.group == group_index:
            return g.weight
    return 0.0


def ensure_vgroup(mesh, name):
    """Get or create a vertex group by name."""
    return mesh.vertex_groups.get(name) or mesh.vertex_groups.new(name=name)
