"""Protected UI entrypoints. No writes, global result caches, or account identifiers."""

from src.auth.session import require_role
from src.database.connection import get_connection


def read_upload_history(state, *, connection_factory=None):
    require_role(state, "admin")
    with (connection_factory or get_connection)() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""SELECT source_file_id,original_filename,byte_size,uploaded_at
                FROM source_files ORDER BY uploaded_at DESC,source_file_id DESC LIMIT 100""")
            rows = list(cursor.fetchall())
    require_role(state, "admin")
    return rows


def validate_local_sources(state):
    require_role(state, "admin")
    from src.etl.active_candidate import prepare_candidate

    candidate = prepare_candidate()
    require_role(state, "admin")
    return {"contracts": candidate.summary["rows"], "warnings":
            sum(finding.severity == "warning" for finding in candidate.findings)}


def read_executive_kpis(state, *, marketing_id=None, sector_id=None, include_context=False, connection_factory=None):
    require_role(state, "executive")
    from src.database.active_kpis import get_active_kpis

    result = get_active_kpis(marketing_id=marketing_id, sector_id=sector_id,
                            include_context=include_context,
                            connection_factory=connection_factory or get_connection)
    require_role(state, "executive")
    return result


def read_monitoring(state, *, connection_factory=None, **filters):
    require_role(state, 'executive')
    from src.database.monitoring import get_monitoring
    result=get_monitoring(connection_factory=connection_factory or get_connection, **filters)
    require_role(state, 'executive')
    return result


def read_maturity(state,*,connection_factory=None,**filters):
    require_role(state,'executive')
    from src.database.maturity import get_maturity
    result=get_maturity(connection_factory=connection_factory or get_connection,**filters)
    require_role(state,'executive')
    return result


def simulate_monitoring_principal(state,*,detail_code,expected_publication_id,months,start_date,
                                  period_unit,connection_factory=None):
    """One chosen contract only; fresh pointer and live access checks around math."""
    require_role(state,'executive')
    if period_unit!='monthly':raise ValueError('Pilih asumsi periode bulanan skenario secara eksplisit.')
    if expected_publication_id is None:raise ValueError('Versi publikasi diperlukan.')
    from src.database.monitoring import get_monitoring
    from src.services.simulation import simulate_principal,compare_scenarios
    args=dict(scope='all',detail_code=detail_code,expected_publication_id=expected_publication_id,
              connection_factory=connection_factory or get_connection)
    context=get_monitoring(**args);row=context.get('detail')
    require_role(state,'executive')
    if row is None:return dict(status='stale_version',result=None)
    result=simulate_principal(row['outstanding_principal'],months,start_date)
    alternatives=compare_scenarios(row['outstanding_principal'],months,start_date)
    latest=get_monitoring(**args)
    require_role(state,'executive')
    if latest.get('detail')!=row:return dict(status='stale_version',result=None)
    return dict(status='available',result=result,alternatives=alternatives,
                publication=context['publication'],financing_code=row['financing_code'])


def analyze_monitoring_model(state,*,detail_code,expected_publication_id,connection_factory=None):
    """Live guards and fresh pointer checks; no result is kept in session/cache."""
    require_role(state,'executive')
    from src.services import model_ui
    if not model_ui.enabled():return dict(status='disabled',model=None)
    from dataclasses import asdict
    from src.database.model_input import read_model_record
    args=dict(detail_code=detail_code,expected_publication_id=expected_publication_id,
              connection_factory=connection_factory or get_connection)
    record=read_model_record(**args)
    require_role(state,'executive')
    if record is None:return dict(status='stale_version',model=None)
    result=model_ui.engine().predict([record])[0]
    require_role(state,'executive')
    latest=read_model_record(**args)  # fresh read transaction after inference
    require_role(state,'executive')
    if latest is None or latest!=record:return dict(status='stale_version',model=None)
    return dict(status='available',publication_id=expected_publication_id,
                financing_code=detail_code,model=asdict(result))


def read_concentration(state, *, connection_factory=None, **filters):
    require_role(state,'executive')
    from src.database.concentration import get_concentration
    result=get_concentration(connection_factory=connection_factory or get_connection,**filters)
    require_role(state,'executive')
    return result


def read_concentration_analysis(state, *, connection_factory=None, **filters):
    require_role(state,'executive')
    from src.database.concentration_analysis import get_concentration_analysis
    result=get_concentration_analysis(connection_factory=connection_factory or get_connection,**filters)
    require_role(state,'executive')
    return result


def read_marketing_portfolio(state, *, marketing_id=None, sector_id=None, connection_factory=None):
    """Reuse one read-only grouped snapshot and the shared KPI denominators."""
    require_role(state,'executive')
    from src.database.concentration import get_concentration
    result=get_concentration(marketing_id=marketing_id,sector_id=sector_id,group_by='marketing',
                             connection_factory=connection_factory or get_connection)
    require_role(state,'executive')
    return result


def read_marketing_analysis(state,*,connection_factory=None,**filters):
    require_role(state,'executive')
    from src.database.marketing_analysis import get_marketing_analysis
    result=get_marketing_analysis(connection_factory=connection_factory or get_connection,**filters)
    require_role(state,'executive')
    return result


def read_historical(state,*,connection_factory=None,**filters):
    require_role(state,'executive')
    from src.database.historical_analysis import get_historical_summary
    result=get_historical_summary(connection_factory=connection_factory or get_connection,**filters)
    require_role(state,'executive')
    return result


def read_simulation_context(state,*,connection_factory=None,**filters):
    require_role(state,'executive')
    from src.database.simulation import get_simulation_context
    result=get_simulation_context(connection_factory=connection_factory or get_connection,**filters)
    require_role(state,'executive')
    return result


def read_history_trends(state,*,connection_factory=None,**selection):
    require_role(state,'executive')
    from src.database.history_trends import get_history_trends
    result=get_history_trends(connection_factory=connection_factory or get_connection, **selection)
    require_role(state,'executive')
    return result
