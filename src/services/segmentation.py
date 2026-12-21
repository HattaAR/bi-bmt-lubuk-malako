"""Read-only K-Means priority segmentation for Perlu Ditinjau active contracts."""
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from statistics import median
from src.services.review_criteria import review_flags
from src.ui.shared.formatters import compact_rupiah, number

SEGMENT_KEYS = ('major_priority', 'moderate_severe', 'partial')
SEGMENT_META = {
    'major_priority': {'label': 'Tunggakan besar', 'tone': 'major'},
    'moderate_severe': {'label': 'Tunggakan kecil–menengah', 'tone': 'moderate'},
    'partial': {'label': 'Tunggakan sebagian', 'tone': 'partial'},
}
SEGMENT_LABELS = {key: meta['label'] for key, meta in SEGMENT_META.items()}
METHOD_INFO = {
    'features': (
        'Sisa pokok (saldo_nominatif)',
        'Tunggakan pokok (tunggakan_pokok)',
        'Porsi tunggakan (tunggakan_pokok / saldo_nominatif)',
    ),
    'scaler': 'MinMaxScaler',
    'algorithm': 'K-Means (k=3, n_init=30, random_state=42)',
}


def _finite_decimal(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        parsed = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return parsed if parsed.is_finite() else None


def _profile_note(key, median_porsi_pct, median_overdue):
    porsi_txt = number(median_porsi_pct, 1) + '%'
    overdue_txt = compact_rupiah(median_overdue, include_thousands=True)
    if key == 'major_priority':
        return f'Porsi tunggakan tinggi, nominal terbesar · median porsi {porsi_txt}, median {overdue_txt}'
    if key == 'moderate_severe':
        return f'Porsi tunggakan tinggi, nominal menengah–kecil · median porsi {porsi_txt}, median {overdue_txt}'
    return f'Sebagian saldo berjalan, porsi tunggakan rendah · median porsi {porsi_txt}, median {overdue_txt}'


def _fallback(dataset_version_id, review_contracts, evaluated_contracts, excluded_contracts, total_overdue, reason):
    return {
        'status': 'insufficient_data',
        'dataset_version_id': dataset_version_id,
        'review_contracts': review_contracts,
        'evaluated_contracts': evaluated_contracts,
        'excluded_contracts': excluded_contracts,
        'total_overdue': total_overdue,
        'silhouette_score': None,
        'assignments': {},
        'segments': [],
        'reason': reason,
        'method': dict(METHOD_INFO),
    }


def _clone_result(result):
    return {
        **result,
        'assignments': dict(result['assignments']),
        'segments': [dict(seg) for seg in result['segments']],
        'method': dict(result['method']),
    }


@lru_cache(maxsize=16)
def _run_cached_kmeans(dataset_version_id, canonical_rows, excluded_contracts):
    evaluated = len(canonical_rows)
    review_contracts = evaluated + excluded_contracts
    total_overdue = sum((Decimal(ovd) for _, _, ovd in canonical_rows), Decimal('0.00'))

    if evaluated < 3:
        return _fallback(
            dataset_version_id, review_contracts, evaluated, excluded_contracts, total_overdue,
            'Segmentasi K-Means memerlukan minimal 3 kontrak daftar pantau yang valid.',
        )

    import numpy as np
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import MinMaxScaler
    kmeans_cls = globals().get('KMeans')
    if kmeans_cls is None:
        from sklearn.cluster import KMeans as kmeans_cls
        globals()['KMeans'] = kmeans_cls

    ids = [fid for fid, _, _ in canonical_rows]
    out_dec = [Decimal(out) for _, out, _ in canonical_rows]
    ovd_dec = [Decimal(ovd) for _, _, ovd in canonical_rows]
    out_f = np.array([float(v) for v in out_dec], dtype=float)
    ovd_f = np.array([float(v) for v in ovd_dec], dtype=float)
    porsi_f = ovd_f / out_f
    x_raw = np.column_stack([out_f, ovd_f, porsi_f])

    if np.allclose(np.ptp(x_raw, axis=0), 0.0):
        return _fallback(
            dataset_version_id, review_contracts, evaluated, excluded_contracts, total_overdue,
            'Seluruh fitur memiliki nilai seragam (variansi nol).',
        )

    x_mm = MinMaxScaler().fit_transform(x_raw)
    if len(np.unique(np.round(x_mm, 12), axis=0)) < 3:
        return _fallback(
            dataset_version_id, review_contracts, evaluated, excluded_contracts, total_overdue,
            'Kombinasi fitur unik kurang dari 3 kelompok untuk K-Means k=3.',
        )

    km = kmeans_cls(n_clusters=3, n_init=30, random_state=42).fit(x_mm)
    raw_labels = [int(lbl) for lbl in km.labels_]
    unique_clusters = sorted(set(raw_labels))
    if len(unique_clusters) < 3:
        return _fallback(
            dataset_version_id, review_contracts, evaluated, excluded_contracts, total_overdue,
            'Hasil klasterisasi membentuk kurang dari 3 klaster aktif.',
        )

    sil = (
        Decimal(f'{float(silhouette_score(x_mm, raw_labels)):.4f}')
        if evaluated > len(unique_clusters)
        else None
    )

    stats = {}
    for cid in unique_clusters:
        idxs = [i for i, lbl in enumerate(raw_labels) if lbl == cid]
        cluster_porsi = [float(porsi_f[i]) for i in idxs]
        cluster_ovd = [ovd_dec[i] for i in idxs]
        cluster_out = [out_dec[i] for i in idxs]
        stats[cid] = {
            'cid': cid,
            'idxs': idxs,
            'contracts': len(idxs),
            'median_porsi': float(median(cluster_porsi)),
            'median_overdue': Decimal(str(median(cluster_ovd))),
            'median_outstanding': Decimal(str(median(cluster_out))),
            'total_overdue': sum(cluster_ovd, Decimal('0.00')),
            'total_outstanding': sum(cluster_out, Decimal('0.00')),
        }

    # Deterministic semantic mapping: lowest median proportion -> Tunggakan sebagian;
    # remaining two split by higher vs lower median overdue principal.
    by_porsi = sorted(
        stats.values(),
        key=lambda s: (s['median_porsi'], s['median_overdue'], s['median_outstanding'], s['cid']),
    )
    partial_cid = by_porsi[0]['cid']
    high_porsi = sorted(
        by_porsi[1:],
        key=lambda s: (-s['median_overdue'], -s['median_outstanding'], s['cid']),
    )
    major_cid = high_porsi[0]['cid']
    moderate_cid = high_porsi[1]['cid']

    raw_to_key = {
        major_cid: 'major_priority',
        moderate_cid: 'moderate_severe',
        partial_cid: 'partial',
    }
    key_to_cid = {v: k for k, v in raw_to_key.items()}

    assignments = {ids[i]: raw_to_key[raw_labels[i]] for i in range(evaluated)}
    segments = []
    for key in SEGMENT_KEYS:
        info = stats[key_to_cid[key]]
        share = (
            (info['total_overdue'] / total_overdue * Decimal(100))
            if total_overdue > 0 else Decimal('0.00')
        )
        med_porsi_pct = Decimal(f"{info['median_porsi'] * 100:.2f}")
        meta = SEGMENT_META[key]
        segments.append({
            'key': key,
            'label': meta['label'],
            'tone': meta['tone'],
            'contracts': info['contracts'],
            'total_overdue': info['total_overdue'],
            'total_outstanding': info['total_outstanding'],
            'arrears_share_percent': share,
            'median_porsi_percent': med_porsi_pct,
            'median_overdue': info['median_overdue'],
            'median_outstanding': info['median_outstanding'],
            'profile_note': _profile_note(key, med_porsi_pct, info['median_overdue']),
        })

    return {
        'status': 'available',
        'dataset_version_id': dataset_version_id,
        'review_contracts': review_contracts,
        'evaluated_contracts': evaluated,
        'excluded_contracts': excluded_contracts,
        'total_overdue': total_overdue,
        'silhouette_score': sil,
        'assignments': assignments,
        'segments': segments,
        'reason': None,
        'method': dict(METHOD_INFO),
    }


def segment_review_contracts(rows, *, dataset_version_id=None):
    """Segment active Perlu Ditinjau contracts using the notebook's K-Means (k=3) pipeline."""
    valid = []
    excluded = 0
    for row in rows:
        overdue = _finite_decimal(row.get('overdue_principal'))
        outstanding = _finite_decimal(row.get('outstanding_principal'))
        code = (row.get('collectibility_code') or '').strip().upper()
        has_arrears, is_npf = review_flags(overdue, code)
        if not (has_arrears or is_npf):
            continue

        fid = row.get('active_fact_id')
        if fid is None:
            fid = row.get('id')
        if (
            fid is None
            or outstanding is None
            or overdue is None
            or outstanding <= 0
            or overdue < 0
            or overdue > outstanding
        ):
            excluded += 1
            continue
        valid.append((fid, outstanding, overdue))

    # Canonical ID sort makes K-Means 100% independent of incoming row order.
    valid.sort(key=lambda item: (isinstance(item[0], str), item[0]))
    canonical_rows = tuple((fid, str(out), str(ovd)) for fid, out, ovd in valid)
    return _clone_result(_run_cached_kmeans(dataset_version_id, canonical_rows, excluded))


def __getattr__(name):
    if name == 'KMeans':
        from sklearn.cluster import KMeans
        globals()['KMeans'] = KMeans
        return KMeans
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
