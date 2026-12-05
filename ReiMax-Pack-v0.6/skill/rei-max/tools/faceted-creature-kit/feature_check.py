"""Does any covering hide a signature feature? Run inside Blender after assembly.

    from feature_check import covered
    report = covered(meshes, cases, cover_group='04 fur')

cases = [(label, name stems, view direction), ...], for example
    [('eyes', ('eye',), (0, 1, 0)), ('left cheek mark', ('cheek mark',), (-1, 0, 0))]
The direction points from the viewer into the model. `cover_group` is the collection holding the fur,
leaves or other covering. Every `covered` count should be 0, or explained by what the reference shows.
"""
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _tree(ob):
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices],
                                [list(p.vertices) for p in ob.data.polygons])


def thick_pieces(meshes, cover_group, limit=.5):
    """fur and leaves should be blades, not stones: compare each covering piece's thickness with its width.

    The three sizes of a piece are measured along its own main axes. `ratio` is thinnest / middle size:
    about 0.3 reads as a leaf or lock, near 1 reads as a pebble. Returns the median and the pieces over
    `limit`, with their share of all pieces.
    """
    import numpy as np
    ratios = []
    for ob in meshes:
        if not any(c.name == cover_group for c in ob.users_collection) or len(ob.data.vertices) < 4:
            continue
        points = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
        points = points - points.mean(axis=0)
        axes = np.linalg.svd(points, full_matrices=False)[2]
        sizes = sorted(np.ptp(points @ axes.T, axis=0))
        ratios.append((float(sizes[0] / max(sizes[1], 1e-9)), ob.name))
    if not ratios:
        return {'pieces': 0}
    over = sorted((r for r in ratios if r[0] > limit), reverse=True)
    return {'pieces': len(ratios), 'median': round(float(np.median([r for r, _ in ratios])), 2),
            'share_over_limit': round(len(over) / len(ratios), 2), 'worst': [(n, round(r, 2)) for r, n in over[:10]]}


def covered(meshes, cases, cover_group):
    """for each feature, shoot a ray at every face turned to the viewer and count those the covering meets first"""
    trees = [(ob, _tree(ob)) for ob in meshes]
    report = {}
    for label, stems, direction in cases:
        direction = Vector(direction).normalized()
        stems = (stems,) if isinstance(stems, str) else tuple(stems)        # ('eye') is a string, not a tuple
        targets = [ob for ob in meshes if ob.name.startswith(stems)]
        if not targets:
            report[label] = 'missing'
            continue
        shots = hidden = 0
        for target in targets:
            turn = target.matrix_world.to_3x3().inverted_safe().transposed()   # normals under non-uniform scale
            for face in target.data.polygons:
                if (turn @ face.normal).normalized().dot(direction) > -.2:      # turned away from this view
                    continue
                origin = target.matrix_world @ face.center - direction * 100
                hits = []
                for ob, tree in trees:
                    hit = tree.ray_cast(origin, direction)
                    if hit[0] is not None:
                        hits.append((hit[3], ob.name, ob))
                if hits:
                    shots += 1
                    first = min(hits, key=lambda h: h[:2])[2]
                    hidden += any(c.name == cover_group for c in first.users_collection)
        report[label] = {'rays': shots, 'covered': hidden}
    return report
