import re
from nltk import sent_tokenize

from src.preprocess.configs import months, timezone_regex_patterns, date_regex_patterns


def get_time(obj):
    """
    Get hour, second and timezone info from timezone string
    Args:
        obj (tuple): tuple with 0 index as index and  string timezone value as list

    Returns:
        dictionary of hours, seconds as int and timezone as string (dict)
    """
    try:
        index, value = obj
        if len(value) == 0:
            return None
        else:
            value = value[0]
        if index == 0:
            split_with_space = value.split(" ")
            time = split_with_space[0][:-2]
            is_pm = True if split_with_space[0][-2:] == "PM" else False

        elif index == 1:
            split_with_space = value.split(" ")
            time = split_with_space[0][:-4]
            is_pm = True if split_with_space[0][-4:] == "P.M." else False

        elif index in [2, 3]:
            split_with_space = value.split(" ")
            time = split_with_space[0]
            is_pm = True if split_with_space[1][-4:] in ["p.m.", "P.M."] else False
        else:
            raise ValueError("Time format not found")

        if ":" in time:
            time_split = time.split(":")
            minutes = int(time_split[1])
            hours = int(time_split[0])
        else:
            hours = int(time)
            minutes = 0
        if is_pm:
            hours += 12
        zone = split_with_space[-1]
        return {'hours': hours, "minutes": minutes, "zone": zone}
    except Exception as e:
        print(e)


def get_dates_indices(sub_text):
    """
    Takes a string, applies regex and returns the result

    Input:
    sub_text(str): text

    Output:
    list of start and end indices of dates
    """
    indices_list = []
    for regex in date_regex_patterns:
        try:
            list_ = [(m.start(0), m.end(0)) for m in re.finditer(regex, sub_text)]
            if len(list_) != 0:
                indices_list = indices_list + list_
            for entry in indices_list:
                month = sub_text[entry[0], entry[1]].split(",")[0].split(" ")[0]
            if month not in months:
                indices_list.remove(entry)

        except Exception as e:
            print(e)

    return indices_list


def get_date_info(file_name):
    """
    Get date, context and timezone information
    Args:
        file_name (str): text file from which we want to extract info

    Returns:
        info list with date, context and zone as key (list)
    """
    with open(file_name, "r") as file_:
        string_with_dates = file_.read()

    list_ = get_dates_indices(string_with_dates)
    info = []
    for start, end in list_:
        if start and end is not None:
            date = string_with_dates[start:end]
            small_context = string_with_dates[start-30:end+30]
            specific_line = ""
            split_context = small_context.split("\n")
            for idx, smaller_context in enumerate(split_context):
                if date in smaller_context:
                    if idx != 0:
                        if not split_context[idx-1].endswith("."):
                            specific_line += split_context[idx-1] + " "
                    specific_line += smaller_context
            time_list = []
            for regex in timezone_regex_patterns:
                time_ = re.findall(regex, specific_line)
                time_list.append(time_)

            time_list = list(map(get_time, list(enumerate(time_list))))
            time_list = list(filter(lambda x: False if x is None else True, time_list))
            # sentences = sent_tokenize(string_with_dates[start - 800: end+200])
            start_limit = 7
            start_limit_counter = 0
            start_limits_dict = {}
            for i in range(len(string_with_dates[0:start-1])):
                double_characters = string_with_dates[start-i-1:start-i+1]
                if "\n" in double_characters:
                    start_limit_counter += 1
                    start_limits_dict[start_limit_counter] = start-i+1
                if start_limit_counter == start_limit:
                    context_start = start-i+1
            if 'context_start' not in locals():
                start_keys_list = list(start_limits_dict.keys())
                if len(start_keys_list) == 0:
                    context_start = 0
                else:
                    farthest = max(start_keys_list)
                    context_start = start_limits_dict[farthest]
            end_limit = 5
            end_limit_counter = 0
            end_limits_dict = {}
            for i in range(len(string_with_dates[end:-1])):
                double_characters = string_with_dates[end + i:end + i + 2]
                # print(double_characters)
                if "\n" in double_characters:
                    end_limit_counter += 1
                    end_limits_dict[end_limit_counter] = end + i
                if end_limit_counter == end_limit:
                    context_end = end + i
            if 'context_end' not in locals():
                end_keys_list = list(end_limits_dict.keys())
                if len(end_keys_list) == 0:
                    context_end = -1
                else:
                    farthest = max(end_keys_list)
                    context_end = end_limits_dict[farthest]
            # print(string_with_dates[context_start-2: context_end+2])
            info.append({
                "date": date,
                "context": string_with_dates[context_start-2: context_end],
                "zone": None if len(time_list) == 0 else time_list[0],
            })
    return info
