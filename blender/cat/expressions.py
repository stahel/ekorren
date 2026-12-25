"""Isolate the game rig's Mouth action for preview.py with EXPRESSIONS=1.
Use WORK for the output and OUT for the rig directory, as in rig.py.
"""
import os
import bpy
from mathutils import Matrix

work = os.environ['WORK']
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.environ.get('OUT',work),'cat.blend'))
scene = bpy.context.scene
rig = bpy.data.objects['CatRig']
rig.animation_data.use_nla = False
for bone in rig.pose.bones:
    bone.matrix_basis = Matrix.Identity(4)
action = bpy.data.actions['Mouth']
rig.animation_data.action = action
rig.animation_data.action_slot = action.slots[0]
scene.frame_start, scene.frame_end = 0, 30
for frame, name in [(0,'Closed'), (6,'Grin'), (15,'Half'), (30,'Open')]:
    scene.timeline_markers.new(name, frame=frame)
scene.frame_set(15)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work,'expressions.blend'))
