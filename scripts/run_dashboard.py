"""Run the real dashboard; use --dev when editing Python sources."""
import argparse
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
# Direct execution sets sys.path[0] to scripts/, not the project root.
# chdir alone does not make src/ importable in that execution mode.
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))


def command_args(*,port=8501,development=False):
    if type(port) is not int or not 1<=port<=65535:raise ValueError('Port must be between 1 and 65535.')
    return ['streamlit','run',str(ROOT/'app.py'),'--server.port',str(port),
            '--server.fileWatcherType','auto' if development else 'none',
            '--server.runOnSave','true' if development else 'false']


def create_app(*,port=8501,development=False):
    """Use Streamlit's public ASGI API; no patching Streamlit server internals."""
    command_args(port=port,development=development)
    os.chdir(ROOT)
    import streamlit as st
    from streamlit import config
    from starlette.middleware import Middleware
    from starlette.routing import Route
    from src.auth.browser_http import BrowserCookieMiddleware,establish_browser_session
    config.get_config_options()
    config.set_option('server.port',port)
    config.set_option('server.fileWatcherType','auto' if development else 'none')
    config.set_option('server.runOnSave',development)
    if development:
        # Queue a new run on the existing runner while imports finish. Immediate
        # replacement runners can race with source-module eviction during saves.
        config.set_option('runner.fastReruns',False)
        # Import definitions once before serving requests. No page execution,
        # queries, model loading or authentication results are cached here.
        # Otherwise each first page import changes sys.modules and makes the
        # native Windows source watcher rescan every installed module mid-run.
        import importlib
        for module in ('home','monitoring','maturity','concentration','concentration_analysis',
                       'marketing','marketing_workload','historical','simulation',
                       'history_trends','methodology','portfolio_summary'):
            importlib.import_module('src.ui.executive.'+module)
        for module in ('upload','history','users'):
            importlib.import_module('src.ui.admin.'+module)
        for module in ('active_kpis','portfolio_quality','monitoring','maturity',
                       'concentration','concentration_analysis','marketing_analysis',
                       'historical_analysis','simulation','history_trends','user_management'):
            importlib.import_module('src.database.'+module)
        config.set_option('server.folderWatchList',[str(ROOT/'assets/css'),str(ROOT/'assets/js')])
        ignored=config.get_option('server.folderWatchBlacklist') or []
        config.set_option('server.folderWatchBlacklist',[*ignored,*[str(ROOT/name) for name in
            ('.venv','.git','.agents','.codex','data','docs','references','tests','bmt_server')]])
    # Select the official navigation API before the first cold deep-link request;
    # otherwise Streamlit initially probes the legacy pages/ directory.
    st.navigation([st.Page(lambda:None,title='Masuk',default=True)],position='hidden')
    return st.App(ROOT/'app.py',routes=[Route('/bmt/session',establish_browser_session,methods=['POST'])],
                  middleware=[Middleware(BrowserCookieMiddleware)])


def launch_options(*,port=8501,development=False):
    from streamlit import config
    create_options={'server.port':port,'server.fileWatcherType':'auto' if development else 'none',
                    'server.runOnSave':development}
    if development:
        create_options['runner.fastReruns']=False
        create_options['server.folderWatchList']=config.get_option('server.folderWatchList')
        create_options['server.folderWatchBlacklist']=config.get_option('server.folderWatchBlacklist')
    return create_options


def _warmup_ml_background():
    """Import numpy/scikit-learn off the startup path so first Monitoring visit is instant."""
    import threading

    def _load():
        try:
            import numpy  # noqa: F401
            from sklearn.cluster import KMeans  # noqa: F401
            from sklearn.metrics import silhouette_score  # noqa: F401
            from sklearn.preprocessing import MinMaxScaler  # noqa: F401
        except Exception:
            pass

    threading.Thread(target=_load, name='bmt-ml-warmup', daemon=True).start()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8501)
    parser.add_argument('--dev',action='store_true',help='Watch source changes and rerun after edits.')
    args=parser.parse_args()
    # Streamlit resolves project configuration and static assets from cwd.
    os.chdir(ROOT)
    print('Development mode: source watching enabled.' if args.dev else
          'Runtime mode: source watching disabled; restart after editing code.')
    app=create_app(port=args.port,development=args.dev)
    _warmup_ml_background()
    app.run(config=launch_options(port=args.port,development=args.dev))


if __name__=='__main__':main()
