import json
from typing import Tuple, Any
from .handler import AbletonMCPHandler

class DeviceHandler(AbletonMCPHandler):
    def __init__(self, manager):
        super().__init__(manager)
        self.class_identifier = "device"

    def init_api(self):
        def create_device_callback(func, *args, include_ids: bool = False):
            def device_callback(params: Tuple[Any]):
                track_index, device_index = int(params[0]), int(params[1])
                device = self.song.tracks[track_index].devices[device_index]
                if (include_ids):
                    rv = func(device, *args, params[0:])
                else:
                    rv = func(device, *args, params[2:])

                if rv is not None:
                    return (track_index, device_index, *rv)

            return device_callback

        methods = [
        ]
        properties_r = [
            "class_name",
            "name",
            "type"
        ]
        properties_rw = [
        ]

        for method in methods:
            self.osc_server.add_handler("/live/device/%s" % method,
                                        create_device_callback(self._call_method, method))

        for prop in properties_r + properties_rw:
            self.osc_server.add_handler("/live/device/get/%s" % prop,
                                        create_device_callback(self._get_property, prop))
            self.osc_server.add_handler("/live/device/start_listen/%s" % prop,
                                        create_device_callback(self._start_listen, prop))
            self.osc_server.add_handler("/live/device/stop_listen/%s" % prop,
                                        create_device_callback(self._stop_listen, prop))
        for prop in properties_rw:
            self.osc_server.add_handler("/live/device/set/%s" % prop,
                                        create_device_callback(self._set_property, prop))

        #--------------------------------------------------------------------------------
        # Device: Get/set parameter lists
        #--------------------------------------------------------------------------------
        def device_get_num_parameters(device, params: Tuple[Any] = ()):
            return len(device.parameters),

        def device_get_parameters_name(device, params: Tuple[Any] = ()):
            return tuple(parameter.name for parameter in device.parameters)

        def device_get_parameters_value(device, params: Tuple[Any] = ()):
            return tuple(parameter.value for parameter in device.parameters)

        def device_get_parameters_min(device, params: Tuple[Any] = ()):
            return tuple(parameter.min for parameter in device.parameters)

        def device_get_parameters_max(device, params: Tuple[Any] = ()):
            return tuple(parameter.max for parameter in device.parameters)

        def device_get_parameters_is_quantized(device, params: Tuple[Any] = ()):
            return tuple(parameter.is_quantized for parameter in device.parameters)

        def device_set_parameters_value(device, params: Tuple[Any] = ()):
            for index, value in enumerate(params):
                device.parameters[index].value = value

        self.osc_server.add_handler("/live/device/get/num_parameters", create_device_callback(device_get_num_parameters))
        self.osc_server.add_handler("/live/device/get/parameters/name", create_device_callback(device_get_parameters_name))
        self.osc_server.add_handler("/live/device/get/parameters/value", create_device_callback(device_get_parameters_value))
        self.osc_server.add_handler("/live/device/get/parameters/min", create_device_callback(device_get_parameters_min))
        self.osc_server.add_handler("/live/device/get/parameters/max", create_device_callback(device_get_parameters_max))
        self.osc_server.add_handler("/live/device/get/parameters/is_quantized", create_device_callback(device_get_parameters_is_quantized))
        self.osc_server.add_handler("/live/device/set/parameters/value", create_device_callback(device_set_parameters_value))

        #--------------------------------------------------------------------------------
        # Device: Get/set individual parameters
        #--------------------------------------------------------------------------------
        def device_get_parameter_value(device, params: Tuple[Any] = ()):
            # Cast to ints so that we can tolerate floats from interfaces such as TouchOSC
            # that send floats by default.
            # https://github.com/ideoforms/AbletonMCP/issues/33
            param_index = int(params[0])
            return param_index, device.parameters[param_index].value
        
        # Uses str_for_value method to return the UI-friendly version of a parameter value (ex: "2500 Hz")
        def device_get_parameter_value_string(device, params: Tuple[Any] = ()):
            param_index = int(params[0])
            return param_index, device.parameters[param_index].str_for_value(device.parameters[param_index].value)
        
        def device_get_parameter_value_listener(device, params: Tuple[Any] = ()):

            def property_changed_callback():
                value = device.parameters[params[2]].value
                self.logger.info("Property %s changed of %s %s: %s" % ('value', 'device parameter', str(params), value))
                self.osc_server.send("/live/device/get/parameter/value", (*params, value,))

                value_string = device.parameters[params[2]].str_for_value(device.parameters[params[2]].value)
                self.logger.info("Property %s changed of %s %s: %s" % ('value_string', 'device parameter', str(params), value_string))
                self.osc_server.send("/live/device/get/parameter/value_string", (*params, value_string,))

            listener_key = ('device_parameter_value', tuple(params))
            if listener_key in self.listener_functions:
               device_get_parameter_remove_value_listener(device, params)

            self.logger.info("Adding listener for %s %s, property: %s" % ('device parameter', str(params), 'value'))
            device.parameters[params[2]].add_value_listener(property_changed_callback)
            self.listener_functions[listener_key] = property_changed_callback

            property_changed_callback()

        def device_get_parameter_remove_value_listener(device, params: Tuple[Any] = ()):
            listener_key = ('device_parameter_value', tuple(params))
            if listener_key in self.listener_functions:
                self.logger.info("Removing listener for %s %s, property %s" % (self.class_identifier, str(params), 'value'))
                listener_function = self.listener_functions[listener_key]
                device.parameters[params[2]].remove_value_listener(listener_function)
                del self.listener_functions[listener_key]
            else:
                self.logger.warning("No listener function found for property: %s (%s)" % (prop, str(params)))

        def device_set_parameter_value(device, params: Tuple[Any] = ()):
            param_index, param_value = params[:2]
            param_index = int(param_index)
            device.parameters[param_index].value = param_value

        def device_get_parameter_name(device, params: Tuple[Any] = ()):
            param_index = int(params[0])
            return param_index, device.parameters[param_index].name

        self.osc_server.add_handler("/live/device/get/parameter/value", create_device_callback(device_get_parameter_value))
        self.osc_server.add_handler("/live/device/get/parameter/value_string", create_device_callback(device_get_parameter_value_string))
        self.osc_server.add_handler("/live/device/set/parameter/value", create_device_callback(device_set_parameter_value))
        self.osc_server.add_handler("/live/device/get/parameter/name", create_device_callback(device_get_parameter_name))
        self.osc_server.add_handler("/live/device/start_listen/parameter/value", create_device_callback(device_get_parameter_value_listener, include_ids = True))
        self.osc_server.add_handler("/live/device/stop_listen/parameter/value", create_device_callback(device_get_parameter_remove_value_listener, include_ids = True))

        #--------------------------------------------------------------------------------
        # Device: Full parameter dump (JSON), Configure mode info
        #--------------------------------------------------------------------------------
        def device_get_parameters_full(params):
            """Return full JSON dump of all device parameters.
            Params: [track_id, device_id]
            Returns JSON: {device_name, class_name, param_count, is_enabled, parameters: [{id, name, value, min, max, default, is_quantized, value_string}]}
            """
            try:
                track_index, device_index = int(params[0]), int(params[1])
                device = self.song.tracks[track_index].devices[device_index]
                result = {
                    "device_name": device.name,
                    "class_name": device.class_name,
                    "track_id": track_index,
                    "device_id": device_index,
                    "param_count": len(device.parameters),
                    "parameters": []
                }
                for i, p in enumerate(device.parameters):
                    param_info = {
                        "id": i,
                        "name": p.name,
                        "value": p.value,
                        "min": p.min,
                        "max": p.max,
                        "is_quantized": p.is_quantized,
                    }
                    try:
                        param_info["value_string"] = p.str_for_value(p.value)
                    except Exception:
                        param_info["value_string"] = str(p.value)
                    try:
                        param_info["default_value"] = p.default_value
                    except Exception:
                        pass
                    result["parameters"].append(param_info)
                return (json.dumps(result),)
            except Exception as e:
                self.logger.error("device/parameters/full error: %s" % e)
                return (json.dumps({"error": str(e)}),)

        self.osc_server.add_handler("/live/device/get/parameters/full", device_get_parameters_full)

        def device_get_configure_list(params):
            """Return current Configure mode parameters (same as parameters for native devices).
            For VST: only parameters user has added to Configure mode.
            Params: [track_id, device_id]
            Returns JSON: {device_name, class_name, configured_count, parameters: [{id, name, value, min, max}]}
            """
            try:
                track_index, device_index = int(params[0]), int(params[1])
                device = self.song.tracks[track_index].devices[device_index]

                # Check if this is a PluginDevice (VST/AU)
                is_plugin = device.class_name in ("PluginDevice", "AuPluginDevice")

                result = {
                    "device_name": device.name,
                    "class_name": device.class_name,
                    "track_id": track_index,
                    "device_id": device_index,
                    "is_plugin": is_plugin,
                    "configured_count": len(device.parameters),
                    "parameters": []
                }
                for i, p in enumerate(device.parameters):
                    result["parameters"].append({
                        "id": i,
                        "name": p.name,
                        "value": p.value,
                        "min": p.min,
                        "max": p.max,
                    })
                return (json.dumps(result),)
            except Exception as e:
                self.logger.error("device/configure/list error: %s" % e)
                return (json.dumps({"error": str(e)}),)

        self.osc_server.add_handler("/live/device/get/configure/list", device_get_configure_list)

        def device_set_is_enabled(params):
            """Enable or disable a device.
            Params: [track_id, device_id, enabled (0/1)]
            """
            try:
                track_index, device_index = int(params[0]), int(params[1])
                enabled = bool(int(params[2]))
                device = self.song.tracks[track_index].devices[device_index]
                # Parameter 0 is always "Device On" for Ableton devices
                device.parameters[0].value = 1.0 if enabled else 0.0
                return (track_index, device_index, int(enabled))
            except Exception as e:
                self.logger.error("device/set/is_enabled error: %s" % e)
                return (-1,)

        self.osc_server.add_handler("/live/device/set/is_enabled", device_set_is_enabled)
