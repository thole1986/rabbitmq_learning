if __package__:
    from .sync_consumer import run
else:
    from sync_consumer import run


if __name__ == '__main__':
    run('WarningsFromC2')
