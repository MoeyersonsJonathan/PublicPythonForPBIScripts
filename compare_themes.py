import json
from pathlib import Path

# File paths
fluent_file = Path("Fluent2-CY26SU03.json")
comparison_file = Path("NBB Power BI theme.json")  # Renamed variable to be more general
output_file = Path("differences_per_visual.md")

def load_json(file_path):
    """Load JSON data from a file."""
    with open(file_path, 'r', encoding='utf-8') as file:
        return json.load(file)

def unpack_visual_settings(settings):
    """Recursively unpack nested visual settings into a flat dictionary."""
    def recursive_unpack(prefix, obj):
        unpacked = {}
        if isinstance(obj, dict):
            # Treat the entire object as a value if it contains specific keys
            if "solid" in obj or "expr" in obj:
                unpacked[prefix] = obj  # Treat as a single unit
            else:
                for key, value in obj.items():
                    new_prefix = f"{prefix} {key}".strip()
                    unpacked.update(recursive_unpack(new_prefix, value))
        elif isinstance(obj, list):
            for index, item in enumerate(obj):
                new_prefix = f"{prefix} [{index}]".strip()
                unpacked.update(recursive_unpack(new_prefix, item))
        else:
            unpacked[prefix] = obj
        return unpacked

    return recursive_unpack("", settings)

def compare_visuals(fluent_data, comparison_data):
    """Compare visuals between two theme files."""
    visuals = {}

    for visual, fluent_settings in fluent_data.get("visualStyles", {}).items():
        comparison_settings = comparison_data.get("visualStyles", {}).get(visual, {})

        for style_preset, fluent_preset_settings in fluent_settings.items():
            comparison_preset_settings = comparison_settings.get(style_preset, {})

            fluent_unpacked = unpack_visual_settings(fluent_preset_settings)
            comparison_unpacked = unpack_visual_settings(comparison_preset_settings)

            all_keys = set(fluent_unpacked.keys()).union(comparison_unpacked.keys())
            differences = {}

            for key in all_keys:
                fluent_value = fluent_unpacked.get(key, "")
                comparison_value = comparison_unpacked.get(key, "")
                if fluent_value != comparison_value:
                    key_parts = key.split(" ")
                    property_name = key_parts[0] if len(key_parts) > 0 else ""
                    setting_name = " ".join(key_parts[1:]) if len(key_parts) > 1 else ""
                    differences[key] = {
                        "StylePreset": style_preset,
                        "Property": property_name,
                        "Setting": setting_name,
                        "Fluent2-CY26SU03": fluent_value,
                        "Comparison Theme": comparison_value
                    }

            if differences:
                if visual not in visuals:
                    visuals[visual] = {}
                visuals[visual][style_preset] = differences

    return visuals

def count_visuals_and_properties(data):
    """Count the number of visuals and properties in the theme."""
    visuals = data.get("visualStyles", {})
    total_visuals = len(visuals)
    total_properties = sum(
        len(unpack_visual_settings(settings))
        for visual_settings in visuals.values()
        for settings in visual_settings.values()
    )
    return total_visuals, total_properties

def generate_markdown(differences, fluent_file_name, comparison_file_name):
    """Generate Markdown content for the differences."""
    fluent_total_visuals, fluent_total_properties = count_visuals_and_properties(load_json(fluent_file))
    comparison_total_visuals, comparison_total_properties = count_visuals_and_properties(load_json(comparison_file))

    lines = [
        f"# Differences Between {fluent_file_name} and {comparison_file_name}\n",
        f"- **{fluent_file_name}**: {fluent_total_visuals} visuals, {fluent_total_properties} properties\n",
        f"- **{comparison_file_name}**: {comparison_total_visuals} visuals, {comparison_total_properties} properties\n",
    ]

    for visual, presets in differences.items():
        fluent_properties = set(
            key for style_preset, settings in load_json(fluent_file).get("visualStyles", {}).get(visual, {}).items()
            for key in unpack_visual_settings(settings).keys()
        )
        comparison_properties = set(
            key for style_preset, settings in load_json(comparison_file).get("visualStyles", {}).get(visual, {}).items()
            for key in unpack_visual_settings(settings).keys()
        )

        only_in_fluent = fluent_properties - comparison_properties
        only_in_comparison = comparison_properties - fluent_properties
        overlapping_properties = fluent_properties & comparison_properties

        lines.append(f"### {visual}\n")
        lines.append(f"- **{fluent_file_name} Properties Only**: {len(only_in_fluent)}\n")
        lines.append(f"- **Overlapping Properties**: {len(overlapping_properties)}\n")
        lines.append(f"- **{comparison_file_name} Properties Only**: {len(only_in_comparison)}\n\n")

        lines.append(f"| Style Preset   | Property       | Sub-Property       | Setting          | {fluent_file_name}       | {comparison_file_name}       |\n")
        lines.append("|----------------|----------------|--------------------|------------------|------------------------|------------------------|\n")

        sorted_rows = []
        for style_preset, settings in presets.items():
            for _, values in settings.items():
                style_preset_name = values.get("StylePreset", "")
                property_name = values.get("Property", "")
                setting_name = values.get("Setting", "")
                fluent_value = values.get("Fluent2-CY26SU03", "❌")
                comparison_value = values.get("Comparison Theme", "❌")

                # Split the setting into sub-property and actual setting if applicable
                sub_property, actual_setting = "", setting_name
                if " " in setting_name:
                    sub_property, actual_setting = setting_name.split(" ", 1)

                sorted_rows.append((style_preset_name, property_name, sub_property, actual_setting, fluent_value, comparison_value))

        # Sort rows by Style Preset, Property, Sub-Property
        sorted_rows.sort(key=lambda x: (x[0], x[1], x[2]))

        for row in sorted_rows:
            lines.append(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} | {row[5]} |\n")

    return "".join(lines)

def main():
    """Main function to compare theme files and generate Markdown."""
    fluent_data = load_json(fluent_file)
    comparison_data = load_json(comparison_file)  # Updated variable name

    differences = compare_visuals(fluent_data, comparison_data)
    markdown_content = generate_markdown(differences, fluent_file.name, comparison_file.name)

    with open(output_file, 'w', encoding='utf-8') as file:
        file.write(markdown_content)

    print(f"Differences written to {output_file}")

if __name__ == "__main__":
    main()