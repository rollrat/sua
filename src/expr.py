"""Expression library: name -> parameters of the face cage.  VRM 1.0 preset names first, then the extra ones.
Brows and mouth carry the mood.  The upper lid only shifts and turns a little (lid, turn), the lash line goes with it unchanged; the iris stays in view unless the eye really shuts."""
EXPR = {
    'happy': dict(joy=1., smile=.90, open=.60, mw=-.16, browup=.45, jaw=.12),
    'angry': dict(browang=1., browk=1.0, lid=.24, turn=-.27, squint=.24, smile=-1.25, mw=-.36),
    'sad': dict(browsad=1.55, browk=.25, lid=.18, turn=.13, squint=.06, smile=-.95, mw=-.62),
    'relaxed': dict(lid=.34, turn=.04, squint=.30, smile=.75, browup=.15),
    'surprised': dict(wide=.85, browup=1.25, browk=.2, open=.62, ou=1., mw=-.92, shock=.55, jaw=.14),
    'aa': dict(open=.92, mw=-.50, jaw=.22), 'ih': dict(open=.30, mw=-.27), 'ou': dict(open=.36, ou=1., mw=-1.14), 'ee': dict(open=.48, mw=-.42, smile=.15, jaw=.06), 'oh': dict(open=.62, ou=1., mw=-.98, jaw=.14),
    'blink': dict(blink=1.),
    'smile': dict(smile=.95, squint=.34, browup=.15, lid=.06),
    'laugh': dict(smile=.95, open=.80, mw=.0, squint=.36, browup=.55, jaw=.16),
    'deadpan': dict(lid=.56, browang=.22, browup=-.25, browk=.2, smile=-.30, mw=-.55),
    'shy': dict(browsad=.95, browup=.20, browk=.1, lid=.16, turn=.06, squint=.22, smile=.40, mw=-.90, wave=.55, look=(0., -.17)),
    'pout': dict(browang=.55, browk=.3, lid=.10, turn=-.08, squint=.14, smile=-.90, mw=-1.0, puff=1.),
    'smug': dict(lid=.34, turn=-.05, squint=.32, browang=.25, browup=.45, browk=.2, smile=1.10, mw=-.12, wave=-1.),
    'troubled': dict(browsad=1.35, browup=.30, browk=.2, wide=.35, shock=.30, smile=-.35, mw=-.50, wave=1.),
    'squint': dict(squint=1., lid=.15), 'wink': dict(joy=1.), 'winkmouth': dict(smile=.90, browup=.10)}          # wink = left eye of the first + mouth of the second, see export_gltf.face_targets
