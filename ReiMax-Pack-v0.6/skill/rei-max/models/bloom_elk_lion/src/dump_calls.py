import sys,json
sys.path.insert(0,'stub'); sys.path.insert(1,r'%USERPROFILE%\Documents\Creatures\Bloom Elk-Lion')
import elk_common as C
import elk_body, elk_head
elk_body.build_torso(); elk_body.build_mane_core(); elk_body.build_legs(); elk_body.build_tail(); elk_body.build_glyphs()
elk_head.build_head(); elk_head.build_antlers()
json.dump(C.CALLS,open('calls.json','w'))
import collections
print(len(C.CALLS), collections.Counter(c['k'] for c in C.CALLS))
print([c['name'] for c in C.CALLS])
