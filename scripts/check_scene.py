import bpy, math
s=bpy.context.scene
assert s.frame_end == 1392
assert tuple(bpy.data.objects['Zr–2.5Nb | 6 × 5 × 1 mm'].dimensions)==(6,5,1)
assert tuple(bpy.data.objects['Y | 10 × 5 × 1 mm'].dimensions)==(10,5,1)
s.frame_set(121)
counts=[]
for frame in [121,937,1033,1129,1225]:
    s.frame_set(frame)
    plates=[o for o in s.objects if ' | hydride ' in o.name and not o.hide_render]
    assert all(math.isclose(o.rotation_euler.z,math.radians(28),abs_tol=1e-6) for o in plates)
    assert all(.16<=o.location.x<=5.84+1e-6 for o in plates)
    counts.append(len(plates))
assert all(a>b for a,b in zip(counts,counts[1:])) and counts[-1]==0
for frame in (265,550,936):
    s.frame_set(frame)
    assert all(o.hide_render for o in s.objects if ' | hydride ' in o.name)
    assert sum(not o.hide_render for o in s.objects if o.name.startswith('400 °C')) == 62
print('Verified dimensions, common platelet angle, declining cooled marker counts, and dissolved-H-only hold.',counts)
