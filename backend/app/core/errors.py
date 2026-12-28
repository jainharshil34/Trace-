class PolicyError(Exception):
    def __init__(self, code: str, criterion: str, status: int = 403):
        super().__init__(criterion)
        self.code = code
        self.criterion = criterion
        self.status = status
