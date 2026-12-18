"""Rigging (hm.py rig / posecheck / assemble --rig).

plan.py       kinematic tree: zones -> bones -> joints (pure Python, no bpy; `rig --tree`)
review.py     checks the bones a zone declared (runs after every zone build)
weights.py    skin weights (numpy)
armature.py   the hm_rig armature and binding parts to it (bpy)
posecheck.py  standard poses and the metrics: penetration, detached parts, stretch, rest drift

This package is outside hmlib/*.py on purpose: changing rigging code never invalidates the
zone build cache (zonehash._lib_digest reads hmlib/*.py only).
"""
