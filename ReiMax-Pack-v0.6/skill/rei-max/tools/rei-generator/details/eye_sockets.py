"""
Reusable Detail Script: Real Boolean-Cut Eye Sockets & Flush Facial Planes.
Harvested from Jungle Spirit — eliminates pop-out eyebrows by carving genuine orbits
directly into any creature's skull mesh via kit.cut().
"""


def carve_eye_sockets_and_eyes(kit, skull_obj, socket_pts, eye_face_pts, recess_col, eye_col, group="02 head"):
    """Carve recessed left/right eye sockets into skull_obj and seat glowing/faceted eyes inside.
    socket_pts: list of (x, u, v) outline points on the +X side of the skull
    eye_face_pts: list of (x, u, v) outline points for the eye surface seated inside the socket
    """
    for sign in (1, -1):
        pocket = [(sign * x, u + du, v) for x, u, v in socket_pts for du in (0, 9)]
        kit.cut(skull_obj, pocket, recess_col)

    pts = list(eye_face_pts) + [(x, u + 4.8, v) for x, u, v in eye_face_pts]
    return kit.hull("eye", pts, eye_col, group, both=True)


def add_flush_relief_plane(kit, name, face_pts, seat_offset, color, group="02 head", both=True):
    """Add a flush sculpted anatomical plane (brow ledge, cheek plane, muzzle pad) rooted into the skull."""
    dx, du, dv = seat_offset
    pts = list(face_pts) + [(x + dx, u + du, v + dv) for x, u, v in face_pts]
    return kit.hull(name, pts, color, group, both=both)
