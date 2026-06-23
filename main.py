import json


from src.preprocess.extract_context import get_date_info


if __name__ == "__main__":
    file_name = "custom_input"
    info_list = get_date_info(f"{file_name}.txt")
    json.dump(info_list, open(f"{file_name}_context.json", "w"),
              sort_keys=True, indent=4)
    # print(json.dumps(info_list, sort_keys=True, indent=4))
