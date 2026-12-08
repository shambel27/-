import datetime as dt
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..auth import verify_password, create_access_token, hash_password
from ..deps import get_current_user, require_roles, write_audit, get_client_ip

router = APIRouter(prefix="/api/auth", tags=["Authentication / ማረጋገጫ"])


@router.post("/login", response_model=schemas.Token)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form.username).first()
    ip = get_client_ip(request)
    if not user or not verify_password(form.password, user.password_hash):
        write_audit(db, None, "login_failed", "user", None,
                    after_data={"attempted_username": form.username}, ip_address=ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="የተጠቃሚ ስም ወይም የይለፍ ቃል ትክክል አይደለም (Invalid username or password)",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="ይህ አካውንት ታግዷል (Account disabled)")

    user.last_login_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    write_audit(db, user, "login", "user", user.id, ip_address=ip)
    return schemas.Token(access_token=token, user=schemas.UserOut.model_validate(user))


@router.get("/me", response_model=schemas.UserOut)
def me(current_user: models.User = Depends(get_current_user)):
    return current_user


# ---------- User management (admin only) ----------
@router.get("/users", response_model=list[schemas.UserOut])
def list_users(db: Session = Depends(get_db),
               user: models.User = Depends(require_roles("admin", "central"))):
    return db.query(models.User).order_by(models.User.id).all()


@router.post("/users", response_model=schemas.UserOut, status_code=201)
def create_user(payload: schemas.UserCreate, request: Request, db: Session = Depends(get_db),
                 user: models.User = Depends(require_roles("admin"))):
    if db.query(models.User).filter(models.User.username == payload.username).first():
        raise HTTPException(400, "ይህ የተጠቃሚ ስም አስቀድሞ ተይዟል (Username already taken)")
    new_user = models.User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        sub_city=payload.sub_city,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    write_audit(db, user, "create", "user", new_user.id,
                after_data={"username": new_user.username, "role": new_user.role.value},
                ip_address=get_client_ip(request))
    return new_user


@router.put("/users/{user_id}", response_model=schemas.UserOut)
def update_user(user_id: int, payload: schemas.UserUpdate, request: Request,
                 db: Session = Depends(get_db),
                 user: models.User = Depends(require_roles("admin"))):
    target = db.query(models.User).filter(models.User.id == user_id).first()
    if not target:
        raise HTTPException(404, "ተጠቃሚ አልተገኘም")
    before = {"full_name": target.full_name, "role": target.role.value,
              "sub_city": target.sub_city, "is_active": target.is_active}
    data = payload.model_dump(exclude_unset=True)
    if "password" in data and data["password"]:
        target.password_hash = hash_password(data.pop("password"))
    for k, v in data.items():
        setattr(target, k, v)
    db.commit()
    db.refresh(target)
    write_audit(db, user, "update", "user", target.id, before_data=before,
                after_data={"full_name": target.full_name, "role": target.role.value,
                            "sub_city": target.sub_city, "is_active": target.is_active},
                ip_address=get_client_ip(request))
    return target
