#-------------------------------------------------------------------------------
# Name:        ModSlaveSettingsRTU
# Purpose:
#
# Author:      ElBar
#
# Created:     17/04/2012
# Copyright:   (c) ElBar 2012
# Licence:     <your licence>
#-------------------------------------------------------------------------------
#!/usr/bin/env python

from PyQt5 import QtGui,QtCore,QtWidgets
from Ui_settingsModbusRTU import Ui_SettingsModbusRTU
from serial.tools import list_ports
import os

import Utils
#add logging capability
import logging

#-------------------------------------------------------------------------------
class ModSlaveSettingsRTUWindow(QtWidgets.QDialog):
    """ Class wrapper for RTU settings ui """

    def __init__(self):
        super(ModSlaveSettingsRTUWindow,self).__init__()
        #init value
        self.rtu_device = ''
        self.baud_rate = 9600
        self.byte_size = 8
        self.parity = 'None'
        self.stop_bits = '1'
        self._logger = logging.getLogger("modbus_tk")
        self.setupUI()

    def _populate_serial_ports(self):
        """Populate the combo box with the serial ports currently present on the host."""
        ports = [port.device for port in list_ports.comports()]
        self.ui.cmbDev.clear()
        self.ui.cmbDev.addItems(ports)
        return ports

    def setupUI(self):
        #create window from ui
        self.ui=Ui_SettingsModbusRTU()
        self.ui.setupUi(self)
        self.ui.cmbDev.setEditable(True)
        self._populate_serial_ports()
        #set init values
        self._set_values()
        #signals-slots
        self.accepted.connect(self._OK_pressed)
        self.rejected.connect(self._cancel_pressed)

    def _set_values(self):
        """set param values to ui"""
        self._logger.debug("event=settings_values_to_ui outcome=ok component=rtu_settings")
        ports = [self.ui.cmbDev.itemText(i) for i in range(self.ui.cmbDev.count())]
        if self.rtu_device:
            self.ui.cmbDev.setCurrentText(self.rtu_device)
        elif ports:
            self.ui.cmbDev.setCurrentIndex(0)
        else:
            self.ui.cmbDev.setCurrentIndex(-1)
        self.ui.cmbBaud.setCurrentIndex(self.ui.cmbBaud.findText(str(self.baud_rate)))
        self.ui.cmbDataBits.setCurrentIndex(self.ui.cmbDataBits.findText(str(self.byte_size)))
        self.ui.cmbParity.setCurrentIndex(self.ui.cmbParity.findText(self.parity))
        self.ui.cmbStopBits.setCurrentIndex(self.ui.cmbStopBits.findText(str(self.stop_bits)))

    def _get_values(self):
        """get param values from ui"""
        self._logger.debug("event=settings_values_from_ui outcome=ok component=rtu_settings")
        self.rtu_device = self.ui.cmbDev.currentText()
        self.baud_rate = self.ui.cmbBaud.currentText()
        self.byte_size = self.ui.cmbDataBits.currentText()
        self.parity = self.ui.cmbParity.currentText()
        self.stop_bits = self.ui.cmbStopBits.currentText()

    def _OK_pressed(self):
        """new values are accepted"""
        self._get_values()

    def _cancel_pressed(self):
        """new values are rejected"""
        self._set_values()

    def showEvent(self,QShowEvent):
        """refresh available ports and set values for controls"""
        self._populate_serial_ports()
        self._set_values()

#-------------------------------------------------------------------------------