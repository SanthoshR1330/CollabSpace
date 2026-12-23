class User:
    def __init__(self, user_id=None, first_name=None, last_name=None, email=None):
        self.user_id = user_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email

    @property
    def user_id(self):
        return self._user_id

    @user_id.setter
    def user_id(self, value):
        self._user_id = value

    @property
    def first_name(self):
        return self._first_name

    @first_name.setter
    def first_name(self, value):
        if value is not None and not 0 < len(value) <= 50:
            raise ValueError("first_name must be 1 to 50 characters")
        self._first_name = value

    @property
    def last_name(self):
        return self._last_name

    @last_name.setter
    def last_name(self, value):
        if value is not None and not 0 < len(value) <= 50:
            raise ValueError("last_name must be 1 to 50 characters")
        self._last_name = value

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        if value is not None and ("@" not in value or len(value) > 100):
            raise ValueError("invalid email")
        self._email = value

    def __repr__(self):
        return f"User({vars(self)})"
