#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
Shared pytest fixtures and configuration for the pymdwizard test suite.

The main job of this module is to make the Qt / QtWebEngine based GUI tests
shut down cleanly. Several widgets (spdom's Leaflet map, the doc Preview)
create a live ``QWebEngineView`` / ``QWebEnginePage``. If those pages are still
alive when Qt tears down the global ``QWebEngineProfile`` at interpreter exit,
Qt prints

    "Release of profile requested but WebEnginePage still not deleted.
     Expect troubles !"

and the process exits non-zero (and can hang) even though every test passed.
That non-zero exit would make CI report failure on a green suite, so we clean
the pages up deterministically at the end of the session instead.
"""

import gc
import socket

import pytest

try:
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import QCoreApplication, QSettings
except ImportError as err:  # pragma: no cover - environment guard
    raise ImportError(err, __file__)


# ---------------------------------------------------------------------------
# Network marker + offline auto-skip
# ---------------------------------------------------------------------------
#
# Tests that hit a live external service (ITIS, DataCite/Crossref, the USGS
# People Picker, arbitrary public URLs) are marked with @pytest.mark.network.
# They are integration checks: valuable, but flaky in CI and impossible to run
# offline. They are skipped automatically when there is no internet
# connectivity, and can be skipped unconditionally with --no-network.
#
# The offline-safe unit tests mock the network boundary and always run.


def pytest_addoption(parser):
    parser.addoption(
        "--no-network",
        action="store_true",
        default=False,
        help="Skip tests marked @pytest.mark.network (live external services).",
    )


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "network: test requires live internet access to an external service.",
    )


def _has_internet(host="8.8.8.8", port=53, timeout=3):
    """Best-effort connectivity probe (DNS port on a public resolver)."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


# Cache the probe so we do not open a socket per test.
_INTERNET_AVAILABLE = None


def pytest_collection_modifyitems(config, items):
    global _INTERNET_AVAILABLE

    force_skip = config.getoption("--no-network")
    if not force_skip and _INTERNET_AVAILABLE is None:
        _INTERNET_AVAILABLE = _has_internet()

    for item in items:
        if "network" not in item.keywords:
            continue
        if force_skip:
            item.add_marker(pytest.mark.skip(reason="--no-network specified"))
        elif not _INTERNET_AVAILABLE:
            item.add_marker(
                pytest.mark.skip(reason="no internet connectivity detected")
            )

# QWebEngine is optional at import time; guard so a non-WebEngine environment
# still collects the non-GUI tests.
try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage

    _HAS_WEBENGINE = True
except ImportError:  # pragma: no cover - environment guard
    _HAS_WEBENGINE = False


def _process_events(app, iterations=5):
    """Pump the Qt event loop a few times so deferred deletions run."""
    if app is None:
        return
    for _ in range(iterations):
        app.processEvents()


def _delete_lingering_webengine_objects(app):
    """
    Explicitly delete any still-alive QWebEngineView / QWebEnginePage objects
    and let Qt process the deferred deletions.

    Widgets that own a web view are not always garbage collected before the
    QWebEngineProfile is torn down. Deleting the pages/views here, while the
    QApplication is still alive, avoids the "WebEnginePage still not deleted"
    teardown crash.
    """
    if not _HAS_WEBENGINE or app is None:
        return

    gc.collect()

    # Walk every object tracked by Python and schedule the web views/pages for
    # deletion. isinstance covers custom page subclasses (e.g.
    # SslTrustingWebEnginePage). Deleting them here, then pumping the event
    # loop, ensures the deferred deletes run before the profile is destroyed.
    for obj in list(gc.get_objects()):
        try:
            is_web = isinstance(obj, (QWebEngineView, QWebEnginePage))
        except (ReferenceError, TypeError):
            continue
        if is_web:
            try:
                obj.deleteLater()
            except (RuntimeError, ReferenceError):
                # Already deleted on the C++ side.
                continue

    _process_events(app)
    gc.collect()
    _process_events(app)


@pytest.fixture(scope="session")
def qapp_session():
    """
    A single session-wide QApplication.

    pytest-qt provides its own ``qapp``; this fixture just guarantees an
    instance exists for the session-scoped teardown below even if no test
    requested ``qtbot`` yet.
    """
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture(scope="session", autouse=True)
def _webengine_teardown():
    """
    Session-scoped, autouse cleanup that deletes lingering QtWebEngine pages
    and views before the interpreter (and the global QWebEngineProfile) tears
    down. Yields to let the whole session run first.
    """
    yield
    app = QApplication.instance() or QCoreApplication.instance()
    _delete_lingering_webengine_objects(app)


# ---------------------------------------------------------------------------
# QSettings isolation
# ---------------------------------------------------------------------------

@pytest.fixture
def isolated_settings(tmp_path):
    """
    Point every ``QSettings(org, app)`` at an ini file in ``tmp_path`` for the
    length of one test, so the test never reads or writes the real settings
    (the registry on Windows) and leaves nothing behind. Stores named by any
    org and app, including the old versioned ones, are redirected too.
    Yields the folder that holds the ini files.
    """
    folder = tmp_path / "qsettings"
    folder.mkdir()
    previous_format = QSettings.defaultFormat()
    QSettings.setDefaultFormat(QSettings.IniFormat)
    for scope in (QSettings.UserScope, QSettings.SystemScope):
        QSettings.setPath(QSettings.IniFormat, scope, str(folder))
    yield folder
    QSettings.setDefaultFormat(previous_format)


# ---------------------------------------------------------------------------
# Application look (style, palette, font, stylesheet)
# ---------------------------------------------------------------------------

@pytest.fixture
def app_look_restored(qapp):
    """
    Put the application's style, palette, font and stylesheet back after the
    test. They belong to the one QApplication shared by the whole session, so
    a test that changes them would otherwise change every test after it.
    """
    style_name = qapp.style().objectName()
    palette = qapp.palette()
    font = qapp.font()
    stylesheet = qapp.styleSheet()
    yield qapp
    qapp.setStyleSheet("")
    qapp.setStyle(style_name)
    qapp.setPalette(palette)
    qapp.setFont(font)
    qapp.setStyleSheet(stylesheet)


@pytest.fixture
def themed_app(app_look_restored, isolated_settings):
    """
    The QApplication with the application theme applied (Fusion, palette,
    font and stylesheet), using empty, temporary settings. Build widgets
    after this fixture has run. The look is restored afterwards.
    """
    from pymdwizard.gui import styles

    styles.apply_theme(app_look_restored)
    return app_look_restored


# ---------------------------------------------------------------------------
# File Geodatabase fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def gdb_path(tmp_path):
    """
    Build a small File Geodatabase in tmp_path and return its path.

    The geodatabase holds two feature classes so the layer-selection path is
    exercised:
        wells: 3 points with 'name' (text) and 'depth' (integer) fields.
        roads: 1 line with a 'name' (text) field.

    It is generated with GDAL's OpenFileGDB driver (write support needs GDAL
    3.6 or later) rather than committed, because a .gdb is a folder of binary
    files.
    """
    from osgeo import ogr, osr

    fname = str(tmp_path / "sample.gdb")
    driver = ogr.GetDriverByName("OpenFileGDB")
    dataset = driver.CreateDataSource(fname)
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(4326)

    wells = dataset.CreateLayer("wells", srs, ogr.wkbPoint)
    wells.CreateField(ogr.FieldDefn("name", ogr.OFTString))
    wells.CreateField(ogr.FieldDefn("depth", ogr.OFTInteger))
    for name, depth, x, y in [
        ("A", 10, -105.0, 40.0),
        ("B", 20, -105.1, 40.1),
        ("C", 30, -105.2, 40.2),
    ]:
        feature = ogr.Feature(wells.GetLayerDefn())
        feature.SetField("name", name)
        feature.SetField("depth", depth)
        feature.SetGeometry(ogr.CreateGeometryFromWkt(f"POINT ({x} {y})"))
        wells.CreateFeature(feature)

    roads = dataset.CreateLayer("roads", srs, ogr.wkbLineString)
    roads.CreateField(ogr.FieldDefn("name", ogr.OFTString))
    feature = ogr.Feature(roads.GetLayerDefn())
    feature.SetField("name", "Main St")
    feature.SetGeometry(
        ogr.CreateGeometryFromWkt("LINESTRING (-105 40, -105.1 40.1)")
    )
    roads.CreateFeature(feature)

    feature = None
    dataset = None  # Close the geodatabase so it is flushed to disk.
    return fname
