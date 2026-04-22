from fastapi import FastAPI, Request, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from typing import Optional
import database as db

db.init_db()

app = FastAPI(title="Aventura CRUD")
templates = Jinja2Templates(directory="templates/crud")
app.mount("/static", StaticFiles(directory="static"), name="static")


def _render(request, template, active, **kwargs):
    return templates.TemplateResponse(
        template,
        {"request": request, "active": active, "error": None, "success": None, **kwargs}
    )


# ==================== INDEX ====================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    counts = {
        "localitzacions": (db.execute_single("SELECT COUNT(*) as n FROM localitzacions") or {}).get("n", 0),
        "camins":         (db.execute_single("SELECT COUNT(*) as n FROM camins") or {}).get("n", 0),
        "objectes":       (db.execute_single("SELECT COUNT(*) as n FROM objectes") or {}).get("n", 0),
        "combinacions":   (db.execute_single("SELECT COUNT(*) as n FROM combinacions") or {}).get("n", 0),
        "interaccions":   (db.execute_single("SELECT COUNT(*) as n FROM interaccions") or {}).get("n", 0),
    }
    inici = db.execute_single("SELECT nom FROM localitzacions WHERE inici=1 LIMIT 1")
    return _render(request, "index.html", "index", counts=counts, inici=inici)


# ==================== LOCALITZACIONS ====================

@app.get("/localitzacions", response_class=HTMLResponse)
async def localitzacions_list(request: Request, error: str = ""):
    locs = db.execute_query("SELECT * FROM localitzacions ORDER BY id")
    return templates.TemplateResponse("localitzacions_list.html", {
        "request": request, "active": "localitzacions",
        "localitzacions": locs,
        "error": error or None, "success": None,
    })


@app.get("/localitzacions/nova", response_class=HTMLResponse)
async def localitzacio_nova(request: Request):
    return _render(request, "localitzacio_form.html", "localitzacions", loc=None)


@app.post("/localitzacions/nova")
async def localitzacio_crear(
    request: Request,
    nom: str = Form(...),
    descripcio: str = Form(""),
    imatge: str = Form(""),
    inici: Optional[str] = Form(None),
):
    nom = nom.strip()
    if not nom:
        return _render(request, "localitzacio_form.html", "localitzacions",
                       loc=None, error="El nom és obligatori")
    if inici:
        db.execute_query("UPDATE localitzacions SET inici=0", fetch=False)
    db.execute_query(
        "INSERT INTO localitzacions (nom, descripcio, imatge, inici) VALUES (?,?,?,?)",
        (nom, descripcio.strip(), imatge.strip(), 1 if inici else 0),
        fetch=False,
    )
    return RedirectResponse(url="/localitzacions", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/localitzacions/{id}/editar", response_class=HTMLResponse)
async def localitzacio_editar(request: Request, id: int):
    loc = db.execute_single("SELECT * FROM localitzacions WHERE id=?", (id,))
    if not loc:
        return RedirectResponse(url="/localitzacions", status_code=status.HTTP_303_SEE_OTHER)
    return _render(request, "localitzacio_form.html", "localitzacions", loc=loc)


@app.post("/localitzacions/{id}/editar")
async def localitzacio_actualitzar(
    request: Request,
    id: int,
    nom: str = Form(...),
    descripcio: str = Form(""),
    imatge: str = Form(""),
    inici: Optional[str] = Form(None),
):
    nom = nom.strip()
    if not nom:
        loc = db.execute_single("SELECT * FROM localitzacions WHERE id=?", (id,))
        return _render(request, "localitzacio_form.html", "localitzacions",
                       loc=loc, error="El nom és obligatori")
    if inici:
        db.execute_query("UPDATE localitzacions SET inici=0 WHERE id != ?", (id,), fetch=False)
    db.execute_query(
        "UPDATE localitzacions SET nom=?, descripcio=?, imatge=?, inici=? WHERE id=?",
        (nom, descripcio.strip(), imatge.strip(), 1 if inici else 0, id),
        fetch=False,
    )
    return RedirectResponse(url="/localitzacions", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/localitzacions/{id}/inici")
async def localitzacio_marcar_inici(id: int):
    db.execute_query("UPDATE localitzacions SET inici=0", fetch=False)
    db.execute_query("UPDATE localitzacions SET inici=1 WHERE id=?", (id,), fetch=False)
    return RedirectResponse(url="/localitzacions", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/localitzacions/{id}/eliminar")
async def localitzacio_eliminar(id: int):
    c = db.execute_single(
        "SELECT COUNT(*) as n FROM camins WHERE localitzacio1=? OR localitzacio2=?", (id, id)
    )
    if c and c["n"] > 0:
        return RedirectResponse(
            url="/localitzacions?error=No+es+pot+eliminar%3A+té+camins+associats",
            status_code=status.HTTP_303_SEE_OTHER,
        )
    db.execute_query("DELETE FROM localitzacions WHERE id=?", (id,), fetch=False)
    return RedirectResponse(url="/localitzacions", status_code=status.HTTP_303_SEE_OTHER)


# ==================== CAMINS ====================

def _camins_list_query():
    return db.execute_query("""
        SELECT c.*,
               l1.nom as nom_loc1,
               l2.nom as nom_loc2
        FROM camins c
        JOIN localitzacions l1 ON c.localitzacio1 = l1.id
        JOIN localitzacions l2 ON c.localitzacio2 = l2.id
        ORDER BY c.id
    """)


@app.get("/camins", response_class=HTMLResponse)
async def camins_list(request: Request):
    return _render(request, "camins_list.html", "camins", camins=_camins_list_query())


@app.get("/camins/nou", response_class=HTMLResponse)
async def cami_nou(request: Request):
    locs = db.execute_query("SELECT id, nom FROM localitzacions ORDER BY nom")
    return _render(request, "cami_form.html", "camins", cami=None, localitzacions=locs)


@app.post("/camins/nou")
async def cami_crear(
    request: Request,
    nom1: str = Form(...),
    nom2: str = Form(...),
    localitzacio1: int = Form(...),
    localitzacio2: int = Form(...),
    tancat: Optional[str] = Form(None),
):
    db.execute_query(
        "INSERT INTO camins (nom1, nom2, localitzacio1, localitzacio2, tancat) VALUES (?,?,?,?,?)",
        (nom1.strip(), nom2.strip(), localitzacio1, localitzacio2, 1 if tancat else 0),
        fetch=False,
    )
    return RedirectResponse(url="/camins", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/camins/{id}/editar", response_class=HTMLResponse)
async def cami_editar(request: Request, id: int):
    cami = db.execute_single("SELECT * FROM camins WHERE id=?", (id,))
    if not cami:
        return RedirectResponse(url="/camins", status_code=status.HTTP_303_SEE_OTHER)
    locs = db.execute_query("SELECT id, nom FROM localitzacions ORDER BY nom")
    return _render(request, "cami_form.html", "camins", cami=cami, localitzacions=locs)


@app.post("/camins/{id}/editar")
async def cami_actualitzar(
    request: Request,
    id: int,
    nom1: str = Form(...),
    nom2: str = Form(...),
    localitzacio1: int = Form(...),
    localitzacio2: int = Form(...),
    tancat: Optional[str] = Form(None),
):
    db.execute_query(
        "UPDATE camins SET nom1=?, nom2=?, localitzacio1=?, localitzacio2=?, tancat=? WHERE id=?",
        (nom1.strip(), nom2.strip(), localitzacio1, localitzacio2, 1 if tancat else 0, id),
        fetch=False,
    )
    return RedirectResponse(url="/camins", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/camins/{id}/eliminar")
async def cami_eliminar(id: int):
    db.execute_query("DELETE FROM camins WHERE id=?", (id,), fetch=False)
    return RedirectResponse(url="/camins", status_code=status.HTTP_303_SEE_OTHER)


# ==================== OBJECTES ====================

def _objectes_amb_loc():
    return db.execute_query("""
        SELECT o.*, l.nom as nom_loc
        FROM objectes o
        LEFT JOIN localitzacions l ON o.localitzacio_id = l.id
        ORDER BY o.id
    """)


@app.get("/objectes", response_class=HTMLResponse)
async def objectes_list(request: Request):
    return _render(request, "objectes_list.html", "objectes", objectes=_objectes_amb_loc())


@app.get("/objectes/nou", response_class=HTMLResponse)
async def objecte_nou(request: Request):
    locs = db.execute_query("SELECT id, nom FROM localitzacions ORDER BY nom")
    return _render(request, "objecte_form.html", "objectes", obj=None, localitzacions=locs)


@app.post("/objectes/nou")
async def objecte_crear(
    request: Request,
    nom: str = Form(...),
    descripcio: str = Form(""),
    imatge: str = Form(""),
    localitzacio_id: str = Form(""),
    pos_x: float = Form(50),
    pos_y: float = Form(50),
    mida: float = Form(10),
    usos: int = Form(-1),
    agafable: Optional[str] = Form(None),
):
    loc_id = int(localitzacio_id) if localitzacio_id.strip() else None
    db.execute_query(
        "INSERT INTO objectes (nom, descripcio, imatge, localitzacio_id, pos_x, pos_y, agafable, usos, mida) VALUES (?,?,?,?,?,?,?,?,?)",
        (nom.strip(), descripcio.strip(), imatge.strip(), loc_id, pos_x, pos_y, 1 if agafable else 0, usos, mida),
        fetch=False,
    )
    return RedirectResponse(url="/objectes", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/objectes/{id}/editar", response_class=HTMLResponse)
async def objecte_editar(request: Request, id: int):
    obj = db.execute_single("SELECT * FROM objectes WHERE id=?", (id,))
    if not obj:
        return RedirectResponse(url="/objectes", status_code=status.HTTP_303_SEE_OTHER)
    locs = db.execute_query("SELECT id, nom FROM localitzacions ORDER BY nom")
    return _render(request, "objecte_form.html", "objectes", obj=obj, localitzacions=locs)


@app.post("/objectes/{id}/editar")
async def objecte_actualitzar(
    request: Request,
    id: int,
    nom: str = Form(...),
    descripcio: str = Form(""),
    imatge: str = Form(""),
    localitzacio_id: str = Form(""),
    pos_x: float = Form(50),
    pos_y: float = Form(50),
    mida: float = Form(10),
    usos: int = Form(-1),
    agafable: Optional[str] = Form(None),
):
    loc_id = int(localitzacio_id) if localitzacio_id.strip() else None
    db.execute_query(
        "UPDATE objectes SET nom=?, descripcio=?, imatge=?, localitzacio_id=?, pos_x=?, pos_y=?, agafable=?, usos=?, mida=? WHERE id=?",
        (nom.strip(), descripcio.strip(), imatge.strip(), loc_id, pos_x, pos_y, 1 if agafable else 0, usos, mida, id),
        fetch=False,
    )
    return RedirectResponse(url="/objectes", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/objectes/{id}/eliminar")
async def objecte_eliminar(id: int):
    db.execute_query("DELETE FROM objectes WHERE id=?", (id,), fetch=False)
    return RedirectResponse(url="/objectes", status_code=status.HTTP_303_SEE_OTHER)


# ==================== COMBINACIONS ====================

def _combinacions_amb_noms():
    return db.execute_query("""
        SELECT c.id, c.objecte_a, c.objecte_b, c.resultat_id,
               oa.nom as nom_a, ob.nom as nom_b, or_.nom as nom_resultat
        FROM combinacions c
        JOIN objectes oa  ON c.objecte_a   = oa.id
        JOIN objectes ob  ON c.objecte_b   = ob.id
        JOIN objectes or_ ON c.resultat_id = or_.id
        ORDER BY c.id
    """)


@app.get("/combinacions", response_class=HTMLResponse)
async def combinacions_list(request: Request):
    return _render(request, "combinacions_list.html", "combinacions",
                   combinacions=_combinacions_amb_noms())


@app.get("/combinacions/nova", response_class=HTMLResponse)
async def combinacio_nova(request: Request):
    objectes = db.execute_query("SELECT id, nom FROM objectes ORDER BY nom")
    return _render(request, "combinacio_form.html", "combinacions", comb=None, objectes=objectes)


@app.post("/combinacions/nova")
async def combinacio_crear(
    objecte_a: int = Form(...),
    objecte_b: int = Form(...),
    resultat_id: int = Form(...),
):
    db.execute_query(
        "INSERT INTO combinacions (objecte_a, objecte_b, resultat_id) VALUES (?,?,?)",
        (objecte_a, objecte_b, resultat_id),
        fetch=False,
    )
    return RedirectResponse(url="/combinacions", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/combinacions/{id}/editar", response_class=HTMLResponse)
async def combinacio_editar(request: Request, id: int):
    comb = db.execute_single("SELECT * FROM combinacions WHERE id=?", (id,))
    if not comb:
        return RedirectResponse(url="/combinacions", status_code=status.HTTP_303_SEE_OTHER)
    objectes = db.execute_query("SELECT id, nom FROM objectes ORDER BY nom")
    return _render(request, "combinacio_form.html", "combinacions", comb=comb, objectes=objectes)


@app.post("/combinacions/{id}/editar")
async def combinacio_actualitzar(
    id: int,
    objecte_a: int = Form(...),
    objecte_b: int = Form(...),
    resultat_id: int = Form(...),
):
    db.execute_query(
        "UPDATE combinacions SET objecte_a=?, objecte_b=?, resultat_id=? WHERE id=?",
        (objecte_a, objecte_b, resultat_id, id),
        fetch=False,
    )
    return RedirectResponse(url="/combinacions", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/combinacions/{id}/eliminar")
async def combinacio_eliminar(id: int):
    db.execute_query("DELETE FROM combinacions WHERE id=?", (id,), fetch=False)
    return RedirectResponse(url="/combinacions", status_code=status.HTTP_303_SEE_OTHER)


# ==================== INTERACCIONS ====================

def _interaccions_amb_noms():
    rows = db.execute_query("""
        SELECT i.*,
               obj.nom as nom_objecte
        FROM interaccions i
        JOIN objectes obj ON i.objecte_id = obj.id
        ORDER BY i.id
    """)
    objectes_map = {o["id"]: o["nom"] for o in db.execute_query("SELECT id, nom FROM objectes")}
    camins_map   = {c["id"]: f"{c['nom1']} ↔ {c['nom2']}" for c in db.execute_query("SELECT id, nom1, nom2 FROM camins")}
    for r in rows:
        if r["target_tipus"] == "objecte":
            r["nom_target"] = objectes_map.get(r["target_id"], str(r["target_id"]))
        else:
            r["nom_target"] = camins_map.get(r["target_id"], str(r["target_id"]))
        r["nom_resultat"] = objectes_map.get(r["resultat_id"]) if r["resultat_id"] else None
    return rows


@app.get("/interaccions", response_class=HTMLResponse)
async def interaccions_list(request: Request):
    return _render(request, "interaccions_list.html", "interaccions",
                   interaccions=_interaccions_amb_noms())


@app.get("/interaccions/nova", response_class=HTMLResponse)
async def interaccio_nova(request: Request):
    objectes = db.execute_query("SELECT id, nom FROM objectes ORDER BY nom")
    camins   = db.execute_query("SELECT id, nom1, nom2 FROM camins ORDER BY id")
    return _render(request, "interaccio_form.html", "interaccions",
                   inter=None, objectes=objectes, camins=camins)


@app.post("/interaccions/nova")
async def interaccio_crear(
    request: Request,
    objecte_id: int = Form(...),
    target_tipus: str = Form(...),
    target_id_obj:  Optional[str] = Form(None),
    target_id_cami: Optional[str] = Form(None),
    resultat_tipus: str = Form(...),
    resultat_id: Optional[str] = Form(None),
    resultat_missatge: str = Form(""),
    consumeix: Optional[str] = Form(None),
):
    target_id = int(target_id_obj) if target_tipus == "objecte" and target_id_obj else \
                int(target_id_cami) if target_id_cami else 0
    res_id = int(resultat_id) if resultat_id and resultat_id.strip() else None
    db.execute_query(
        "INSERT INTO interaccions (objecte_id, target_tipus, target_id, resultat_tipus, resultat_id, resultat_missatge, consumeix) VALUES (?,?,?,?,?,?,?)",
        (objecte_id, target_tipus, target_id, resultat_tipus, res_id, resultat_missatge.strip(), 1 if consumeix else 0),
        fetch=False,
    )
    return RedirectResponse(url="/interaccions", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/interaccions/{id}/editar", response_class=HTMLResponse)
async def interaccio_editar(request: Request, id: int):
    inter = db.execute_single("SELECT * FROM interaccions WHERE id=?", (id,))
    if not inter:
        return RedirectResponse(url="/interaccions", status_code=status.HTTP_303_SEE_OTHER)
    objectes = db.execute_query("SELECT id, nom FROM objectes ORDER BY nom")
    camins   = db.execute_query("SELECT id, nom1, nom2 FROM camins ORDER BY id")
    return _render(request, "interaccio_form.html", "interaccions",
                   inter=inter, objectes=objectes, camins=camins)


@app.post("/interaccions/{id}/editar")
async def interaccio_actualitzar(
    request: Request,
    id: int,
    objecte_id: int = Form(...),
    target_tipus: str = Form(...),
    target_id_obj:  Optional[str] = Form(None),
    target_id_cami: Optional[str] = Form(None),
    resultat_tipus: str = Form(...),
    resultat_id: Optional[str] = Form(None),
    resultat_missatge: str = Form(""),
    consumeix: Optional[str] = Form(None),
):
    target_id = int(target_id_obj) if target_tipus == "objecte" and target_id_obj else \
                int(target_id_cami) if target_id_cami else 0
    res_id = int(resultat_id) if resultat_id and resultat_id.strip() else None
    db.execute_query(
        "UPDATE interaccions SET objecte_id=?, target_tipus=?, target_id=?, resultat_tipus=?, resultat_id=?, resultat_missatge=?, consumeix=? WHERE id=?",
        (objecte_id, target_tipus, target_id, resultat_tipus, res_id, resultat_missatge.strip(), 1 if consumeix else 0, id),
        fetch=False,
    )
    return RedirectResponse(url="/interaccions", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/interaccions/{id}/eliminar")
async def interaccio_eliminar(id: int):
    db.execute_query("DELETE FROM interaccions WHERE id=?", (id,), fetch=False)
    return RedirectResponse(url="/interaccions", status_code=status.HTTP_303_SEE_OTHER)


# ==================== IMPORTADOR MARIADB ====================

@app.get("/importar", response_class=HTMLResponse)
async def importar_get(request: Request):
    return _render(request, "importar.html", "", resultat=None)


@app.post("/importar", response_class=HTMLResponse)
async def importar_post(request: Request):
    try:
        import database_mariadb as mdb
        locs  = mdb.mariadb_fetch_all("SELECT id, nom, descripcio, imatge FROM localitzacions")
        cams  = mdb.mariadb_fetch_all("SELECT id, nom1, nom2, localitzacio1, localitzacio2, tancat FROM camins")
        objs  = mdb.mariadb_fetch_all("SELECT id, nom, descripcio, imatge, localitzacio_id, pos_x, pos_y, agafable, usos FROM objectes")
        combs = mdb.mariadb_fetch_all("SELECT id, objecte_a, objecte_b, resultat_id FROM combinacions")
        ints  = mdb.mariadb_fetch_all("SELECT id, objecte_id, target_tipus, target_id, resultat_tipus, resultat_id, resultat_missatge, consumeix FROM interaccions")
    except Exception as e:
        return _render(request, "importar.html", "", resultat=None, error=f"Error connectant a MariaDB: {e}")

    import sqlite3
    from config import DB_PATH
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.executescript("""
            DELETE FROM interaccions;
            DELETE FROM combinacions;
            DELETE FROM objectes;
            DELETE FROM camins;
            DELETE FROM localitzacions;
            DELETE FROM sqlite_sequence WHERE name IN ('interaccions','combinacions','objectes','camins','localitzacions');
        """)

        for r in locs:
            conn.execute(
                "INSERT INTO localitzacions (id, nom, descripcio, imatge, inici) VALUES (?,?,?,?,0)",
                (r["id"], r["nom"], r.get("descripcio") or "", r.get("imatge") or "")
            )
        for r in cams:
            conn.execute(
                "INSERT INTO camins (id, nom1, nom2, localitzacio1, localitzacio2, tancat) VALUES (?,?,?,?,?,?)",
                (r["id"], r["nom1"], r["nom2"], r["localitzacio1"], r["localitzacio2"], 1 if r["tancat"] else 0)
            )
        for r in objs:
            conn.execute(
                "INSERT INTO objectes (id, nom, descripcio, imatge, localitzacio_id, pos_x, pos_y, agafable, usos, mida) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (r["id"], r["nom"], r.get("descripcio") or "", r.get("imatge") or "",
                 r.get("localitzacio_id"), r.get("pos_x", 50), r.get("pos_y", 50),
                 1 if r.get("agafable") else 0, r.get("usos", -1), r.get("mida", 10))
            )
        for r in combs:
            conn.execute(
                "INSERT INTO combinacions (id, objecte_a, objecte_b, resultat_id) VALUES (?,?,?,?)",
                (r["id"], r["objecte_a"], r["objecte_b"], r["resultat_id"])
            )
        for r in ints:
            conn.execute(
                "INSERT INTO interaccions (id, objecte_id, target_tipus, target_id, resultat_tipus, resultat_id, resultat_missatge, consumeix) VALUES (?,?,?,?,?,?,?,?)",
                (r["id"], r["objecte_id"], r["target_tipus"], r["target_id"],
                 r["resultat_tipus"], r.get("resultat_id"), r.get("resultat_missatge") or "",
                 1 if r.get("consumeix") else 0)
            )

        conn.execute("PRAGMA foreign_keys = ON")
        conn.commit()
    finally:
        conn.close()

    resultat = {
        "localitzacions": len(locs),
        "camins":         len(cams),
        "objectes":       len(objs),
        "combinacions":   len(combs),
        "interaccions":   len(ints),
    }
    return _render(request, "importar.html", "", resultat=resultat)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
