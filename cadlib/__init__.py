class CadlibError(Exception):
    """Base for expected failures (missing font, failed check): projects
    report these as one line, not a traceback."""
