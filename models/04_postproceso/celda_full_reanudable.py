# ===== FULL reanudable: guarda cada modelo apenas termina y escribe la submission después de cada ronda =====
# Sirve en los tres casos:
#  a) la sesión sigue abierta después de un corte: corre SOLO esta celda (usa lo que ya está en memoria, no repite M);
#  b) reiniciaste el kernel: corre las celdas de arriba (sin la de "Correr todo") y esta: lee params_M.json y salta lo ya entrenado;
#  c) Save & Run All: si hay params_M.json (en /kaggle/working o como dataset) salta M; si no, corre M primero.
import gc, sys, pickle, shutil
sys.last_traceback = None; gc.collect()
if dev == 'cuda': torch.cuda.empty_cache()
CK = os.path.join(OUT, 'ckpt_FULL'); os.makedirs(CK, exist_ok=True)

def cargar_params():
    global PARAMS
    if isinstance(globals().get('PARAMS'), dict) and PARAMS.get('fold') == VAL_FOLD:
        print('parámetros del fold', VAL_FOLD, 'tomados de la memoria'); return True
    cands = [os.path.join(OUT, f'params_{VAL_FOLD}.json'), PARAMS_FILE]
    cands = [p for p in cands if p and os.path.exists(p)]
    if not cands: return False
    PARAMS = json.load(open(cands[0])); print('parámetros leídos de', cands[0], '· scores M:', PARAMS.get('scores'))
    return True

def podar_variantes():
    used = {k for W in PARAMS['stack'] for k, w in W.items() if w > 0}
    if used & set(VARIANTS):
        for k in [k for k in VARIANTS if k not in used]: VARIANTS.pop(k); print('variante sin peso en M, no se entrena en FULL:', k)
    print('variantes que se entrenan en FULL:', list(VARIANTS))

def full_reanudable():
    global ACC, NSV, FEU_T, FOLD, USE_AMP
    if globals().get('FOLD') != 'FULL' or 'P_ridge' not in globals():   # etapas de FULL previas a la U-Net
        FOLD = 'FULL'; print(f'\n{"=" * 25} FOLD FULL (reanudable) {"=" * 25}')
        s1_split(); s2_inputs(); s3_ridge(); s3b_gbm()
    else:
        print('[FULL] ridge y LightGBM de FULL ya están en memoria: sigo con la U-Net')
    if FE_UNET:                                                   # mismas entradas extra que s5_train
        arrs = []
        for k in FE_UNET:
            a = FE[k]
            a = np.broadcast_to(a[:, None, None, :], (N_, 70, 35, a.shape[-1])) if a.ndim == 2 else a
            a = (a - a[TRAIN_ROWS].mean((0, 1, 2))) / (a[TRAIN_ROWS].std((0, 1, 2)) + 1e-6)
            arrs.append(np.ascontiguousarray(a.transpose(0, 3, 1, 2)))
        FEU_T = tt(np.concatenate(arrs, 1)); del arrs
    ACC = {}; NSV = {k: 0 for k in VARIANTS}; t_mod = []; nuevos = 0
    fin = T_START + TIME_BUDGET_H * 3600 - 20 * 60                # margen para el ensamble y la submission
    def ck(name, s): return os.path.join(CK, f'{name}_s{s}.pkl')
    def escribir(msg):
        s6_ensemble(); s7_submission(); print(f'[FULL] submission escrita · {msg} · semillas por variante: {NSV}')
    parar = False
    for s in range(SEEDS_FULL):
        for name in VARIANTS:
            f = ck(name, s)
            if os.path.exists(f):
                one = pickle.load(open(f, 'rb')); print(f'[FULL] {name} · seed {s}: ya estaba guardado, no se reentrena')
            else:
                est = np.mean(t_mod) if t_mod else 12 * 60
                if time.time() + est * 1.05 > fin:
                    print(f'[FULL] sin tiempo para otro modelo (~{est/60:.0f} min, quedan {(fin-time.time())/60:.0f} min)'); parar = True; break
                grid = sorted({e for c in PARAMS['epochs'][name] for e in window(c, range(1, EPOCHS + 1))})
                main, ACC = ACC, {}                               # train_unet suma en ACC: lo separo para guardar solo este modelo
                t1 = time.time(); m = train_unet(100 * VARIANT_IDX[name] + s, name, grid); t_mod.append(time.time() - t1)
                one, ACC = ACC, main
                if USE_AMP and not all(np.isfinite(a_).all() for a_ in one.values()):   # seguro: si AMP da NaN, se repite sin AMP
                    print(f'[FULL] {name} · seed {s}: predicción con NaN usando AMP → lo repito sin AMP'); USE_AMP = False
                    del m; main, ACC = ACC, {}; m = train_unet(100 * VARIANT_IDX[name] + s, name, grid); one, ACC = ACC, main
                torch.save(m.state_dict(), os.path.join(OUT, f'unet_FULL_{name}_s{s}.pt')); del m
                if dev == 'cuda': torch.cuda.empty_cache()
                pickle.dump(one, open(f + '.tmp', 'wb'), protocol=4); os.replace(f + '.tmp', f); nuevos += 1
                print(f'[FULL] {name} · seed {s} guardado · {(time.time()-T_START)/3600:.1f} h desde el inicio')
            for k_, a_ in one.items(): acc_add(k_, a_)
            NSV[name] += 1; del one
        if parar: break
        escribir(f'ronda {s + 1} de {SEEDS_FULL} completa')    # si algo se corta, ya tienes una submission válida
    if parar and any(NSV.values()) and min(NSV.values()) > 0 and len(set(NSV.values())) > 1:
        escribir('ronda incompleta (las variantes con más semillas pesan igual, solo promedian más)')
    print('[FULL] listo · modelos nuevos en esta corrida:', nuevos, '· semillas por variante:', NSV)

if not cargar_params():
    if RUN_VALIDATION: run_fold(VAL_FOLD); cargar_params()           # sin params_M.json: primero el fold M (como la celda original)
    else: PARAMS = DEFAULT_PARAMS; print('⚠️ NO encontré params_M.json: uso los valores por defecto.')
podar_variantes()
full_reanudable()
print('Scores de validación:', PARAMS.get('scores'))
print('Archivos:', sorted(os.path.basename(p) for p in glob.glob(os.path.join(OUT, 'submission_FULL*.csv'))))
