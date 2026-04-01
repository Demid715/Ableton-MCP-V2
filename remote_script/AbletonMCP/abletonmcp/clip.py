import re
from typing import Tuple, Callable, Any, Optional
from .handler import AbletonMCPHandler
import Live

def note_name_to_midi(name):
    """ Maps a MIDI note name (D3, C#6) to a value.
    Assumes that middle C is C4. """
    note_names = [["C"],
                  ["C#", "Db"],
                  ["D"],
                  ["D#", "Eb"],
                  ["E"],
                  ["F"],
                  ["F#", "Gb"],
                  ["G"],
                  ["G#", "Ab"],
                  ["A"],
                  ["A#", "Bb"],
                  ["B"]]

    for index, names in enumerate(note_names):
        if name in names:
            return index
    return None

class ClipHandler(AbletonMCPHandler):
    def __init__(self, manager):
        super().__init__(manager)
        self.class_identifier = "clip"
        self._clip_notes_cache = []
        self._automation_points = {}  # (track, scene, param_type, p1, p2) -> [(time, value)]

    def init_api(self):
        def create_clip_callback(func, *args, pass_clip_index=False):
            """
            Creates a callback that expects the following set of arguments:
              (track_index, clip_index, *args)

            The callback then extracts the relevant `Clip` object from the current Song,
            and calls `func` with this `Clip` object plus any additional *args.

            pass_clip_index is a bit of an ugly hack, although seems like the lesser of
            evils for scenarios where the track/clip index is needed (as a clip is unable
            to query its own index). Other alternatives include _always_ passing track/clip
            index to the callback, but this adds arg clutter to every single callback.
            """

            def clip_callback(params: Tuple[Any]) -> Tuple:
                #--------------------------------------------------------------------------------
                # Cast to int to support clients such as TouchOSC that, by default, pass all
                # numeric arguments as float.
                #--------------------------------------------------------------------------------
                track_index, clip_index = int(params[0]), int(params[1])
                track = self.song.tracks[track_index]
                clip = track.clip_slots[clip_index].clip
                if pass_clip_index:
                    rv = func(clip, *args, tuple(params[0:]))
                else:
                    rv = func(clip, *args, tuple(params[2:]))

                if rv is not None:
                    return (track_index, clip_index, *rv)

            return clip_callback

        methods = [
            "fire",
            "stop",
            "duplicate_loop", 
            "remove_notes_by_id"
        ]
        properties_r = [
            "end_time",
            "file_path",
            "gain_display_string",
            "has_groove",
            "is_midi_clip",
            "is_audio_clip",
            "is_overdubbing",
            "is_playing",
            "is_recording",
            "is_triggered",
            "length",
            "playing_position",
            "sample_length",
            "start_time",
            "will_record_on_start"
            ## TODO list:
            ##"groove", ## if other than None, says "Error handling OSC message: Infered arg_value type is not supported"
            ## is_arrangement_clip            
            ##"warp_markers", ## "Infered arg_value type is not supported"
            ##"view", ##"Infered arg_value type is not supported"
        ]
        properties_rw = [
            "color",
            "color_index",
            "end_marker",
            "gain",
            "launch_mode",
            "launch_quantization",
            "legato",
            "loop_end",
            "loop_start",
            "looping",
            "muted",
            "name",
            "pitch_coarse",
            "pitch_fine",
            "position",
            "ram_mode",
            "start_marker",
            "velocity_amount",
            "warp_mode",
            "warping",
        ]

        for method in methods:
            self.osc_server.add_handler("/live/clip/%s" % method,
                                        create_clip_callback(self._call_method, method))

        for prop in properties_r + properties_rw:
            self.osc_server.add_handler("/live/clip/get/%s" % prop,
                                        create_clip_callback(self._get_property, prop))
            self.osc_server.add_handler("/live/clip/start_listen/%s" % prop,
                                        create_clip_callback(self._start_listen, prop, pass_clip_index=True))
            self.osc_server.add_handler("/live/clip/stop_listen/%s" % prop,
                                        create_clip_callback(self._stop_listen, prop, pass_clip_index=True))
        for prop in properties_rw:
            self.osc_server.add_handler("/live/clip/set/%s" % prop,
                                        create_clip_callback(self._set_property, prop))

        def clip_get_notes(clip, params: Tuple[Any] = ()):
            if len(params) == 4:
                pitch_start, pitch_span, time_start, time_span = params
            elif len(params) == 0:
                pitch_start, pitch_span, time_start, time_span = 0, 127, -8192, 16384
            else:
                raise ValueError("Invalid number of arguments for /clip/get/notes. Either 0 or 4 arguments must be passed.")
            notes = clip.get_notes_extended(pitch_start, pitch_span, time_start, time_span)
            all_note_attributes = []
            for note in notes:
                all_note_attributes += [note.pitch, note.start_time, note.duration, note.velocity, note.mute]
            return tuple(all_note_attributes)

        def clip_add_notes(clip, params: Tuple[Any] = ()):
            notes = []
            for offset in range(0, len(params), 5):
                pitch, start_time, duration, velocity, mute = params[offset:offset + 5]
                note = Live.Clip.MidiNoteSpecification(start_time=start_time,
                                                       duration=duration,
                                                       pitch=pitch,
                                                       velocity=velocity,
                                                       mute=mute)
                notes.append(note)
            clip.add_new_notes(tuple(notes))

        def clip_remove_notes(clip, params: Tuple[Any] = ()):
            if len(params) == 4:
                pitch_start, pitch_span, time_start, time_span = params
            elif len(params) == 0:
                pitch_start, pitch_span, time_start, time_span = 0, 127, -8192, 16384
            else:
                raise ValueError("Invalid number of arguments for /clip/remove/notes. Either 0 or 4 arguments must be passed.")
            clip.remove_notes_extended(pitch_start, pitch_span, time_start, time_span)

        self.osc_server.add_handler("/live/clip/get/notes", create_clip_callback(clip_get_notes))
        self.osc_server.add_handler("/live/clip/add/notes", create_clip_callback(clip_add_notes))
        self.osc_server.add_handler("/live/clip/remove/notes", create_clip_callback(clip_remove_notes))

        #--------------------------------------------------------------------------------
        # Clip Automation Envelopes (Task 5)
        #
        # param_type: 0=volume, 1=pan, 2=send (p1=send_index), 3=device (p1=device_id, p2=param_id)
        # All handlers are standalone (not using create_clip_callback) because they
        # need access to both track and clip objects for parameter resolution.
        #--------------------------------------------------------------------------------

        def _resolve_param(track_index, param_type, p1=0, p2=0):
            """Resolve a DeviceParameter from type and indices."""
            track = self.song.tracks[track_index]
            if param_type == 0:
                return track.mixer_device.volume
            elif param_type == 1:
                return track.mixer_device.panning
            elif param_type == 2:
                return track.mixer_device.sends[int(p1)]
            elif param_type == 3:
                return track.devices[int(p1)].parameters[int(p2)]
            else:
                raise ValueError("Unknown param_type: %d" % param_type)

        def clip_automation_create(params):
            """Create/access automation envelope on a clip parameter.
            Params: (track_id, scene_id, param_type, [p1], [p2])
            Returns: (track_id, scene_id, 1) on success.
            """
            try:
                track_index = int(params[0])
                scene_index = int(params[1])
                param_type = int(params[2])
                p1 = int(params[3]) if len(params) > 3 else 0
                p2 = int(params[4]) if len(params) > 4 else 0

                track = self.song.tracks[track_index]
                clip = track.clip_slots[scene_index].clip
                param = _resolve_param(track_index, param_type, p1, p2)

                # Access the automation envelope (creates it if needed)
                clip.automation_envelope(param)

                key = (track_index, scene_index, param_type, p1, p2)
                if key not in self._automation_points:
                    self._automation_points[key] = []

                self.logger.info("Automation envelope created: track=%d scene=%d param_type=%d p1=%d p2=%d"
                                 % (track_index, scene_index, param_type, p1, p2))
                return (track_index, scene_index, 1)
            except Exception as e:
                self.logger.error("clip/automation/create error: %s" % e)
                return (-1, -1, 0)

        def clip_automation_insert(params):
            """Insert a point into clip automation envelope.
            Params: (track_id, scene_id, param_type, p1, p2, time, value)
            Returns: (track_id, scene_id, time, value) on success.
            """
            try:
                track_index = int(params[0])
                scene_index = int(params[1])
                param_type = int(params[2])
                p1 = int(params[3])
                p2 = int(params[4])
                time = float(params[5])
                value = float(params[6])

                track = self.song.tracks[track_index]
                clip = track.clip_slots[scene_index].clip
                param = _resolve_param(track_index, param_type, p1, p2)

                envelope = clip.automation_envelope(param)
                envelope.insert_step(time, 0.0, value)

                key = (track_index, scene_index, param_type, p1, p2)
                if key not in self._automation_points:
                    self._automation_points[key] = []
                self._automation_points[key].append((time, value))

                self.logger.info("Automation point inserted: track=%d scene=%d time=%.3f value=%.3f"
                                 % (track_index, scene_index, time, value))
                return (track_index, scene_index, time, value)
            except Exception as e:
                self.logger.error("clip/automation/insert error: %s" % e)
                return (-1, -1, 0.0, 0.0)

        def clip_automation_get(params):
            """Get automation points from cache.
            Params: (track_id, scene_id, param_type, [p1], [p2])
            Returns: (count, time1, val1, time2, val2, ...) — count is number of points.
            """
            try:
                track_index = int(params[0])
                scene_index = int(params[1])
                param_type = int(params[2])
                p1 = int(params[3]) if len(params) > 3 else 0
                p2 = int(params[4]) if len(params) > 4 else 0

                key = (track_index, scene_index, param_type, p1, p2)
                points = self._automation_points.get(key, [])

                result = [len(points)]
                for t, v in sorted(points, key=lambda x: x[0]):
                    result.extend([t, v])
                return tuple(result)
            except Exception as e:
                self.logger.error("clip/automation/get error: %s" % e)
                return (0,)

        def clip_automation_clear(params):
            """Clear automation envelope on a clip parameter.
            Params: (track_id, scene_id, param_type, [p1], [p2])
            Returns: (track_id, scene_id, 1) on success.
            """
            try:
                track_index = int(params[0])
                scene_index = int(params[1])
                param_type = int(params[2])
                p1 = int(params[3]) if len(params) > 3 else 0
                p2 = int(params[4]) if len(params) > 4 else 0

                track = self.song.tracks[track_index]
                clip = track.clip_slots[scene_index].clip
                param = _resolve_param(track_index, param_type, p1, p2)

                clip.clear_envelope(param)

                key = (track_index, scene_index, param_type, p1, p2)
                self._automation_points.pop(key, None)

                self.logger.info("Automation envelope cleared: track=%d scene=%d param_type=%d"
                                 % (track_index, scene_index, param_type))
                return (track_index, scene_index, 1)
            except Exception as e:
                self.logger.error("clip/automation/clear error: %s" % e)
                return (-1, -1, 0)

        self.osc_server.add_handler("/live/clip/automation/create", clip_automation_create)
        self.osc_server.add_handler("/live/clip/automation/insert", clip_automation_insert)
        self.osc_server.add_handler("/live/clip/automation/get", clip_automation_get)
        self.osc_server.add_handler("/live/clip/automation/clear", clip_automation_clear)

        def clips_filter_handler(params: Tuple):
            # TODO: Pre-cache clip notes
            if len(self._clip_notes_cache) == 0:
                self.logger.warning("Building clip notes cache...")
                self._build_clip_name_cache()
            else:
                self.logger.warning("Found existing clip notes cache (len = %d)" % len(self._clip_notes_cache))
            note_indices = [note_name_to_midi(name) for name in params]

            self.logger.warning("Got note indices: %s" % note_indices)
            for track_index, track in enumerate(self.song.tracks):
                for clip_slot_index, clip_slot in enumerate(track.clip_slots):
                    clip_notes_list = self._clip_notes_cache[track_index][clip_slot_index]
                    if clip_notes_list:
                        clip = clip_slot.clip
                        if all(note in note_indices for note in clip_notes_list):
                            clip.muted = False
                        else:
                            clip.muted = True

        self.osc_server.add_handler("/live/clips/filter", clips_filter_handler)

        def clips_unfilter_handler(params: Tuple):
            track_start = params[0] if len(params) > 0 else 0
            track_end = params[1] if len(params) > 1 else len(self.song.tracks)

            self.logger.info("Unfiltering tracks: %d .. %d" % (track_start, track_end))
            for track in self.song.tracks[track_start:track_end]:
                for clip_slot in track.clip_slots:
                    if clip_slot.has_clip:
                        clip = clip_slot.clip
                        clip.muted = False

        self.osc_server.add_handler("/live/clips/unfilter", clips_unfilter_handler)

    def _build_clip_name_cache(self):
        regex = "([_-])([A-G][A-G#b1-9-]*)$"
        for track_index, track in enumerate(self.song.tracks):
            self._clip_notes_cache.append([])
            for clip_slot_index, clip_slot in enumerate(track.clip_slots):
                self._clip_notes_cache[-1].append([])
                if clip_slot.has_clip:
                    clip = clip_slot.clip
                    clip_name = clip.name
                    match = re.search(regex, clip_name)
                    if match:
                        clip_notes_str = match.group(2)
                        clip_notes_str = re.sub("[1-9]", "", clip_notes_str)
                        clip_notes_list = clip_notes_str.split("-")
                        clip_notes_list = [note_name_to_midi(name) for name in clip_notes_list]
                        self._clip_notes_cache[-1][-1] = clip_notes_list
