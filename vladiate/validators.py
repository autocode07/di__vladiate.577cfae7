import re

from vladiate.exceptions import ValidationException, BadValidatorException


class Validator(object):
    ''' Generic Validator class '''

    def __init__(self):
        self.fail_count = 0

    @property
    def bad(self):
        ''' Return something containing the "bad" fields '''
        raise NotImplementedError

    def validate(self, field, row):
        ''' Validate the given field. Also is given the row context '''
        raise NotImplementedError


class CastValidator(Validator):
    ''' Validates that a field can be cast to a float '''

    def __init__(self):
        super(CastValidator, self).__init__()
        self.invalid_set = set([])

    def validate(self, field, row={}):
        try:
            if (field or not self.empty_ok):
                self.cast(field)
        except ValueError as e:
            self.invalid_set.add(field)
            raise ValidationException(e)

    @property
    def bad(self):
        return self.invalid_set


class FloatValidator(CastValidator):
    ''' Validates that a field can be cast to a float '''

    def __init__(self, empty_ok=False):
        super(FloatValidator, self).__init__()
        self.empty_ok = empty_ok
        self.cast = float


class IntValidator(CastValidator):
    ''' Validates that a field can be cast to an int '''

    def __init__(self, empty_ok=False):
        super(IntValidator, self).__init__()
        self.empty_ok = empty_ok
        self.cast = int


class SetValidator(Validator):
    ''' Validates that a field is in the given set '''

    def __init__(self, valid_set=[], empty_ok=False):
        super(SetValidator, self).__init__()
        self.valid_set = set(valid_set)
        self.invalid_set = set([])
        if empty_ok:
            self.valid_set.add('')

    def validate(self, field, row={}):
        if field not in self.valid_set:
            self.invalid_set.add(field)
            raise ValidationException(
                "'{}' is not in {}".format(field, self.valid_set))

    @property
    def bad(self):
        return self.invalid_set


class UniqueValidator(Validator):
    """ Validates that a field is unique within the file """

    def __init__(self, unique_with=[]):
        super(UniqueValidator, self).__init__()
        self.unique_with = unique_with
        self.seen = set()
        self.duplicates = set()

    def _precheck_unique_with(self, row):
        if not self.unique_with:
            return None
        
        # Create a tuple of values from the specified fields for composite uniqueness
        composite_key = []
        for field_name in self.unique_with:
            composite_key.append(row.get(field_name, ''))
        return tuple(composite_key)

    def validate(self, field, row={}):
        if self.unique_with:
            # For composite uniqueness, create a key that includes the current field and unique_with fields
            composite_key = self._precheck_unique_with(row)
            if composite_key is not None:
                # Add the current field to the composite key
                full_key = (field,) + composite_key
            else:
                full_key = field
        else:
            full_key = field
        
        if full_key in self.seen:
            self.duplicates.add(full_key)
            raise ValidationException(
                "Field value '{}' is not unique".format(field)
            )
        else:
            self.seen.add(full_key)

    @property
    def bad(self):
        return self.duplicates


class RegexValidator(Validator):
    ''' Validates that a field matches a given regex '''

    def __init__(self, pattern=r'di^', empty_ok=False):
        super(RegexValidator, self).__init__()
        self.regex = re.compile(pattern)
        self.empty_ok = empty_ok
        self.failures = set([])

    def validate(self, field, row={}):
        if not self.regex.match(field) and (field or not self.empty_ok):
            self.failures.add(field)
            raise ValidationException(
                "'{}' does not match pattern /{}/".format(field, self.regex))

    @property
    def bad(self):
        return self.failures


class RangeValidator(Validator):
    def __init__(self, low, high):
        self.fail_count = 0
        self.low = low
        self.high = high
        self.outside = set()

    def validate(self, field, row={}):
        try:
            value = float(field)
            if not self.low <= value <= self.high:
                raise ValueError
        except ValueError:
            self.outside.add(field)
            raise ValidationException(
                "'{}' is not in range {} to {}".format(
                    field, self.low, self.high
                )
            )

    @property
    def bad(self):
        return self.outside


class EmptyValidator(Validator):
    ''' Validates that a field is always empty '''

    def __init__(self):
        super(EmptyValidator, self).__init__()
        self.nonempty = set([])

    def validate(self, field, row={}):
        if field != '':
            self.nonempty.add(field)
            raise ValidationException(
                "'{}' is not an empty string".format(field)
            )

    @property
    def bad(self):
        return self.nonempty


class NotEmptyValidator(Validator):
    ''' Validates that a field is not empty '''

    def __init__(self):
        self.fail_count = 0
        self.failed = False

    def validate(self, field, row={}):
        if field == '':
            self.failed = True
            raise ValidationException("Row has emtpy field in column")

    @property
    def bad(self):
        return self.failed


class Ignore(Validator):
    ''' Ignore a given field. Never fails '''

    def validate(self, field, row={}):
        pass

    @property
    def bad(self):
        pass
