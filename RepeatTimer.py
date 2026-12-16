#-------------------------------------------------------------------------------
# Name:        RepeatTimer
# Purpose:
#
# Author:      elbar
#
# Created:     26/03/2012
# Copyright:   (c) elbar 2012
# Licence:     <your licence>
#-------------------------------------------------------------------------------
#!/usr/bin/env python

import threading

#add logging capability
import logging

#-------------------------------------------------------------------------------
class RepeatTimer(threading.Thread):

    def __init__(self, interval, function, iterations=0, args=[], kwargs={}):
        threading.Thread.__init__(self)
        self._logger = logging.getLogger("modbus_tk")
        self.interval = interval
        self.function = function
        self.iterations = iterations
        self.args = args
        self.kwargs = kwargs
        self.finished = threading.Event()

    def run(self):
        count = 0
        self._logger.info("event=repeat_timer_started outcome=ok interval=%s iterations=%s", self.interval, self.iterations)
        while not self.finished.is_set() and (self.iterations <= 0 or count < self.iterations):
            self.finished.wait(self.interval)
            if not self.finished.is_set():
                try:
                    self.function(*self.args, **self.kwargs)
                except Exception:
                    self._logger.exception("event=repeat_timer_callback_failed outcome=unexpected interval=%s",
                                           self.interval)
                count += 1
        self._logger.info("event=repeat_timer_stopped outcome=ok interval=%s iterations=%s count=%d",
                          self.interval, self.iterations, count)

    def cancel(self):
        self.finished.set()

#-------------------------------------------------------------------------------
