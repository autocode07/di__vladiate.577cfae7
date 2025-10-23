from __future__ import division
import csv
from collections import defaultdict
from vladiate.exceptions import ValidationException
from vladiate.validators import EmptyValidator
from vladiate import logs


class Vlad(object):

    def __init__(self, source, validators={}, default_validator=EmptyValidator,
                 delimiter=None, ignore_missing_validators=False):
        self.logger = logs.logger
        self.failures = defaultdict(lambda: defaultdict(list))
        self.missing_validators = None
        self.missing_fields = None
        self.source = source
        self.validators = validators or getattr(self, 'validators', {})
        self.delimiter = delimiter or getattr(self, 'delimiter', ',')
        self.line_count = 0
        self.ignore_missing_validators = ignore_missing_validators

        self.validators.update({
            field: [default_validator()]
            for field, value in self.validators.items() if not value
        })

    def _log_debug_failures(self):
        for field_name, field_failure in self.failures.items():
            self.logger.debug("\nFailure on field: \"{}\":".format(field_name))
            for i, (row, errors) in enumerate(field_failure.items()):
                self.logger.debug("  {}:{}".format(self.source, row))
                for error in errors:
                    self.logger.debug("    {}".format(error))

    def _log_validator_failures(self):
        for field_name, validators_list in self.validators.items():
            for validator in validators_list:
                if validator.bad:
                    self.logger.error(
                        "  {} failed {} time(s) ({:.1%}) on field: '{}'".format(
                            validator.__class__.__name__, validator.fail_count,
                            validator.fail_count / self.line_count, field_name))
                    try:
                        # If self.bad is iterable, it contains the fields which
                        # caused it to fail
                        invalid = list(validator.bad)
                        shown = [
                            "'{}'".format(field) for field in invalid[:99]
                        ]
                        hidden = [
                            "'{}'".format(field)
                            for field in invalid[99:]
                        ]
                        self.logger.error(
                            "    Invalid fields: [{}]".format(", ".join(shown)))
                        if hidden:
                            self.logger.error(
                                "    ({} more suppressed)".format(len(hidden)))
                    except TypeError:
                        pass

    def _log_missing_validators(self):
        self.logger.error("  Missing validators for:")
        self._log_missing(self.missing_validators)

    def _log_missing_fields(self):
        self.logger.error("  Missing expected fields:")
        self._log_missing(self.missing_fields)

    def _log_missing(self, missing_items):
        self.logger.error(
            "{}".format("\n".join([
                "    '{}': [],".format(field)
                for field in sorted(missing_items)])))

    def validate(self):
        """TODO: Implement this function"""
        with open(self.source, 'r') as csvfile:
            # Create CSV reader with specified delimiter
            reader = csv.DictReader(csvfile, delimiter=self.delimiter)
        
            # Get fieldnames from the CSV
            csv_fields = set(reader.fieldnames or [])
            validator_fields = set(self.validators.keys())
        
            # Check for missing validators and fields
            self.missing_validators = csv_fields - validator_fields
            self.missing_fields = validator_fields - csv_fields
        
            # Process each row
            for row_num, row in enumerate(reader, start=2):  # Start at 2 since row 1 is header
                self.line_count += 1
            
                # Apply validators to each field
                for field_name, validators_list in self.validators.items():
                    if field_name in row:
                        field_value = row[field_name]
                    
                        for validator in validators_list:
                            try:
                                if not validator(field_value):
                                    # Validation failed
                                    error_msg = getattr(validator, 'message', 'Validation failed')
                                    self.failures[field_name][row_num].append(error_msg)
                            except Exception as e:
                                # Validator raised an exception
                                self.failures[field_name][row_num].append(str(e))
    
        # Log debug failures
        self._log_debug_failures()
    
        # Log validator failures
        self._log_validator_failures()
    
        # Log missing validators if any and not ignoring them
        if self.missing_validators and not self.ignore_missing_validators:
            self._log_missing_validators()
    
        # Log missing fields if any
        if self.missing_fields:
            self._log_missing_fields()
    
        # Check if there were any failures and raise exception
        has_failures = (
            bool(self.failures) or 
            (self.missing_validators and not self.ignore_missing_validators) or
            bool(self.missing_fields)
        )
    
        if has_failures:
            raise ValidationException("Validation failed")
