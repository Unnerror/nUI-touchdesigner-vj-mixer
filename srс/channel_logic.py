# channel_logic.py

def get_active_player(channel_comp):
    return channel_comp.fetch('active_player', 0)


def get_free_player(channel_comp):
    active = channel_comp.fetch('active_player', 0)
    return 1 - active


def set_active_player(channel_comp, index):
    channel_comp.store('active_player', int(index))


def get_movie_in_player(channel_comp, player_index):
    movie = channel_comp.op(f'player_{player_index + 1}')
    if not movie:
        print(f'player_{player_index + 1} not found')
        return None
    return movie


def play_clip(channel_comp, file_path):
    free = get_free_player(channel_comp)
    active = get_active_player(channel_comp)
    
    # stop and clear the previously active player
    movie_old = get_movie_in_player(channel_comp, active)
    if movie_old:
        movie_old.par.play = 0
        movie_old.par.file = 'C:/Program Files/Derivative/TouchDesigner/Samples/Map/Black.tiff'
        movie_old.par.reloadpulse.pulse()

    movie = get_movie_in_player(channel_comp, free)
    if not movie:
        return False

    sw = channel_comp.op('switch1')
    if not sw:
        print('switch1 not found')
        return False

    movie.par.file = file_path
    movie.par.reloadpulse.pulse()
    movie.par.cuepulse.pulse()
    movie.par.play = 1
    sw.par.index = free
    set_active_player(channel_comp, free)
    print(f'{channel_comp.name}: active player -> {free}, file -> {file_path}')
    return True


def retrigger_active(channel_comp):
    active = get_active_player(channel_comp)
    movie = get_movie_in_player(channel_comp, active)
    if not movie:
        return False
    movie.par.cuepulse.pulse()
    movie.par.play = 1
    print(f'{channel_comp.name}: retrigger active player {active}')
    return True

def stop_player(channel_comp, player_index):

    movie = get_movie_in_player(channel_comp, player_index)
    if not movie:
        return False

    # stop playback
    movie.par.play = 0

    # clear file
    movie.par.file = 'C:/Program Files/Derivative/TouchDesigner/Samples/Map/Black.tiff'

    # reload file
    movie.par.reloadpulse.pulse()


def reset_player(channel_comp, player_index):

    movie = get_movie_in_player(channel_comp, player_index)
    if not movie:
        return False

    # stop playback
    movie.par.play = 0

    # reset speed
    movie.par.speed = 1

    # reset loop
    movie.par.loopcrossfade = 0

    # reset cue position
    movie.par.cuepulse.pulse()

    # clear file
    movie.par.file = 'C:/Program Files/Derivative/TouchDesigner/Samples/Map/Black.tiff'

    # reload file
    movie.par.reloadpulse.pulse()

    print(f'{channel_comp.name}: player_{player_index+1} reset')

    return True