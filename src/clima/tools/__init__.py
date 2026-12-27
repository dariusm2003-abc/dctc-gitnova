from importlib import import_module


def load_tools() -> None:
    import_module("clima.tools.tool.get_weather")
    import_module("clima.tools.tool.temperature_tools")
    import_module("clima.tools.tool.weather_metric_tools")
    import_module("clima.tools.tool.annual_temperature_trend")
