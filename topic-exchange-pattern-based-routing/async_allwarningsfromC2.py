if __package__:
    from .async_consumer import run
else:
    from async_consumer import run


if __name__ == '__main__':
    run('WarningsFromC2')
