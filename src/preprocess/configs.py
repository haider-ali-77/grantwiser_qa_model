months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December",
          "january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december",
          "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
          "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

timezone_regex_patterns = [r"[0-9]*:[0-9]*[P|A]M [A-z]*", r"[0-9]*:[0-9]*[P|A].M. [A-z]*",
                           r"[0-9]* [p|a].m. [A-z]*", r"[0-9]*:[0-9]* [P|A].M. [A-z]*"]

date_regex_patterns = [r"[A-z]* [0-9]{2}, [0-9]{4}", r"[A-z]* [0-9]{1}, [0-9]{4}"]
