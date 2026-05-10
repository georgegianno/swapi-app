class ImportLogger:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.info = []

    def warn(self, message, context=None):
        self.warnings.append({'message': message, 'context': context})

    def error(self, message, context=None):
        self.errors.append({'message': message, 'context': context})

    def skipped(self, reason, item=None):
        self.warnings.append({
            'type': 'skipped',
            'reason': reason,
            'item': item
        })

    def success(self, message, context=None):
        self.info.append({
            'message': message,
            'context': context
        })