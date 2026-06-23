import os
import json
import yaml
import re

from transformers import pipeline

from src.preprocess.configs import date_regex_patterns, timezone_regex_patterns


class QAPipeline:
    def __init__(self, config_filename):
        with open(config_filename, "r") as stream:
            try:
                self.config = yaml.safe_load(stream)
            except yaml.YAMLError as exc:
                raise exc

        self.model_name = self.config["model_name"]
        self.questions_filename = self.config["questions_filename"]
        self.qa_model = self._load_model(top_k=3)

    def _load_model(self, top_k):
        """
        Load QA model
        Args:
            top_k (int): how many answers to get

        Returns:
            qa model pipeline
        """
        return pipeline('question-answering', model=self.model_name, tokenizer=self.model_name, top_k=top_k)

    def get_model_response(self, question, context, best_answer_only=True):
        """
        Get model response from question and context
        Args:
            question (str): QA model question
            context (str): QA model context
            best_answer_only (bool): if just want best answer

        Returns:
            best answer found (str) or answers (list)
        """
        qa_input = {
            'question': question,
            'context': context
        }
        response = self.qa_model(qa_input)
        if best_answer_only:
            best_answer = response[0]['answer']
            return best_answer
        return list(map(lambda x: x["answer"], response))

    def is_valid(self, char):
        if char.isdigit():
            return True
        if char.isalpha():
            return True
        if char.isspace():
            return True
        return False

    def is_event_id(self, string):
        string = re.sub('\s+', ' ', string)
        if len(string) > 12:
            return False
        if "§" in string:
            return False
        flag_l = False
        flag_n = False
        date_regex_patterns = [r"[A-z]* [0-9]{2}, [0-9]{4}", r"[A-z]* [0-9]{1}, [0-9]{4}"]
        for regex in date_regex_patterns:
            list_ = [(m.start(0), m.end(0)) for m in re.finditer(regex, string)]
            if len(list_) > 0:
                return False
        for i in string:
            if i.isalpha():
                flag_l = True
            if i.isdigit():
                flag_n = True
        return flag_l and flag_n

    def get_event_info(self, date, context):
        """
        Get event information from different questions from the same context and date
        Args:
            date (str): Date of the event
            context (str): context of QA model

        Returns:
            logs to save (dict)
        """
        logs = {"date": date, "context": context, "question_answers": []}
        formatted_questions = json.load(open(self.questions_filename, "r"))
        for question in formatted_questions["questions"]:
            question_answers_object = {"questions": {"event": ""}, "answers": {"event": ""}}
            event_id = ""
            if "event_id" in question:
                event_id_question_string = question["event_id"]
                event_id_question_string = event_id_question_string.format(date=date)
                event_id = self.get_model_response(event_id_question_string, context)
                question_answers_object["questions"]["event_id"] = event_id_question_string
                question_answers_object["answers"]["event_id"] = event_id
            event_question_string = question["event"]
            event_question_string = event_question_string.format(date=date, event_id=event_id)
            event_name = self.get_model_response(event_question_string, context)
            question_answers_object["questions"]["event"] = event_question_string
            question_answers_object["answers"]["event"] = event_name
            logs["question_answers"].append(question_answers_object)
        return logs

    def is_valid_event_name(self, event):
        event = event.replace("\n", "")
        is_digit = False
        is_char = False
        is_valid_entry = True
        for regex in date_regex_patterns + timezone_regex_patterns:
            list_ = [(m.start(0), m.end(0)) for m in re.finditer(regex, event)]
            if len(list_) > 0:
                is_valid_entry = False
                print("false because find date or time")
        for char in event:
            is_digit += char.isdigit()
            is_char += char.isalpha()
        if not is_char and not is_digit:
            is_valid_entry = False
            print("false because empty")
        return is_valid_entry

    def get_conditional_event(self, date, context):
        """
        Get event name from default questions
        Args:
            date (str): Date of the event
            context (str): context of QA model

        Returns:
            event name (str)
        """

        event_name_question_string = self.config["default_event_name_question"]
        event_name_question_string = event_name_question_string.format(date=date)
        event_names = self.get_model_response(event_name_question_string, context, best_answer_only=False)
        for idx, event_name in enumerate(event_names):
            if self.is_event_id(event_name):
                event_id_question_string = self.config["default_event_name_question"]
                event_id_question_string = event_id_question_string.format(date=date)
                event_id = self.get_model_response(event_id_question_string, context)
                event_id = "".join(filter(self.is_valid, event_id))
                event_name_question_string = self.config["default_event_name_with_id_question"]
                event_name_question_string = event_name_question_string.format(date=date, event_id=event_id)
                event_name = self.get_model_response(event_name_question_string, context, best_answer_only=False)
                if isinstance(event_name, str):
                    event_name = "".join(filter(self.is_valid, event_name))
                else:
                    is_valid = []
                    for event in event_name:
                        is_valid_entry = self.is_valid_event_name(event)
                        is_valid.append(is_valid_entry)

                    event_list = list(filter(lambda x: is_valid[x[0]], enumerate(event_name)))
                    if len(event_list) > 0:
                        event_name = event_list[0][1]
                    else:
                        event_name = event_id
                break
            else:
                is_valid = self.is_valid_event_name(event_name)
                if not is_valid:
                    if idx == len(event_names)-1:
                        event_name = event_names[0]
                    else:
                        continue
                break

        return event_name.replace("\n", "")

    def __call__(self, preprocessed_filename):
        """
        Run the pipeline on the context json which is formatted like
        [
            {
                "context": QA model context (str),
                "date": date of event (str),
                "zone": {
                    "hours": hours (int),
                    "minutes": minutes (int),
                    "zone": time_zone (str)
                } or null
            }, ...
        ] 
        Args:
            preprocessed_filename (str): name of preprocessed file with context and date extracted previously

        """
        logs_dir = self.config["logs_dir"]
        context_list = json.load(open(preprocessed_filename, "r"))
        answers_list = []
        os.makedirs(logs_dir, exist_ok=True)
        for context_dict in context_list:
            context = re.sub('\n+', ' ', context_dict["context"])
            date = context_dict["date"]
            answer_logs = self.get_event_info(date, context)
            answers_list.append(answer_logs)
        file_name_wo_ext = preprocessed_filename.split(".")[0]
        counter = 0
        while True:
            log_path = f"{logs_dir}/{file_name_wo_ext}_answers_{counter}.json"
            if os.path.exists(log_path):
                counter += 1
            else:
                break
        json.dump(
            {
                "model_name": self.model_name,
                "file_name": preprocessed_filename,
                "answers_list": answers_list
            }, open(log_path, "w"), sort_keys=True, indent=4)
