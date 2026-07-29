def pytest_addoption(parser):
    # Check if --headed option is already registered (e.g. by pytest-playwright)
    already_registered = False
    for opt in parser._anonymous.options:
        if "--headed" in opt.names():
            already_registered = True
            break
    if not already_registered:
        for group in parser._groups:
            for opt in group.options:
                if "--headed" in opt.names():
                    already_registered = True
                    break
            if already_registered:
                break

    if not already_registered:
        parser.addoption(
            "--headed",
            action="store_true",
            default=False,
            help="Run tests in headed mode"
        )
