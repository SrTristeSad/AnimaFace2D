"""Biblioteca original, reutilizável e combinável de poses e movimentos 2D."""
from animaface2d.core.face import FacePose
from animaface2d.core.auto_motion import mix_poses
from animaface2d.core.errors import ProjectDataError

EXPRESSIONS={
    "Neutra":FacePose(),
    "Felicidade":FacePose(smile=.83,brows=.16,blink_left=.17,blink_right=.17,mouth_wide=.34),
    "Tristeza":FacePose(smile=-.65,brows=.38,blink_left=.22,blink_right=.22,gaze_left_y=.22,gaze_right_y=.22,tilt=.12),
    "Raiva":FacePose(smile=-.57,brows=-.82,blink_left=.28,blink_right=.28,mouth_wide=.20),
    "Medo":FacePose(smile=-.36,brows=.88,mouth_open=.28,mouth_wide=.65,tilt=-.14),
    "Surpresa":FacePose(brows=.95,mouth_open=.65,mouth_round=.75),
    "Nojo":FacePose(smile=-.85,brows=-.35,blink_left=.48,blink_right=.30,mouth_open=.12,mouth_wide=.16,turn=.16),
}

# Tempos normalizados; início e fim neutros permitem aplicar como clipe.
MOVEMENTS={
    "Piscar":((0.,FacePose()),(.45,FacePose(blink_left=1,blink_right=1)),(1.,FacePose())),
    "Piscar olho esquerdo":((0.,FacePose()),(.45,FacePose(blink_left=1)),(1.,FacePose())),
    "Piscar olho direito":((0.,FacePose()),(.45,FacePose(blink_right=1)),(1.,FacePose())),
    "Acenar com a cabeça":((0.,FacePose()),(.25,FacePose(tilt=.36)),(.5,FacePose(tilt=-.25)),(.75,FacePose(tilt=.22)),(1.,FacePose())),
    "Negar com a cabeça":((0.,FacePose()),(.25,FacePose(turn=-.55)),(.5,FacePose(turn=.55)),(.75,FacePose(turn=-.28)),(1.,FacePose())),
    "Olhar à esquerda":((0.,FacePose()),(.2,FacePose(gaze_left_x=-.7,gaze_right_x=-.7)),(.8,FacePose(gaze_left_x=-.7,gaze_right_x=-.7)),(1.,FacePose())),
    "Olhar à direita":((0.,FacePose()),(.2,FacePose(gaze_left_x=.7,gaze_right_x=.7)),(.8,FacePose(gaze_left_x=.7,gaze_right_x=.7)),(1.,FacePose())),
    "Levantar sobrancelhas":((0.,FacePose()),(.4,FacePose(brows=.8)),(.65,FacePose(brows=.8)),(1.,FacePose())),
}

def expression_pose(name,intensity=1.,other=None,other_intensity=0.):
    if name not in EXPRESSIONS or (other is not None and other not in EXPRESSIONS):
        raise ProjectDataError("Expressão desconhecida.")
    a=FacePose().blend(EXPRESSIONS[name],intensity)
    b=FacePose().blend(EXPRESSIONS[other],other_intensity) if other else FacePose()
    return mix_poses(a,b)

def movement_keys(name,start,duration,intensity,end):
    from animaface2d.core.timeline import PoseKey
    if name not in MOVEMENTS or not 0<=start<end or not .05<=duration<=end-start+1e-9:
        raise ProjectDataError("Movimento excede a duração disponível.")
    return tuple(PoseKey(min(end,start+t*duration),FacePose().blend(p,intensity)) for t,p in MOVEMENTS[name])
