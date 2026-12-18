#-------------------------------------------------------------------------------
# Name:        pyModSlave
# Purpose:
#
# Author:      ElBar
#
# Created:     29/02/2012
# Copyright:   (c) ElBar 2012
# Licence:     <your licence>
# Logging Levels
# CRITICAL : 50
# ERROR : 40
# WARNING : 30
# INFO : 20
# DEBUG : 10
# NOTSET : 0
#
#-------------------------------------------------------------------------------
#!/usr/bin/env python

import sys
import os
import subprocess
import webbrowser
from PyQt5 import QtGui,QtWidgets,QtCore
import logging # add logging capability
import configparser # config file parser

def get_base_path():
    """Get base path for resources, works both in development and when bundled with PyInstaller."""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

from Ui_mainwindow import Ui_MainWindow
from ModSlaveAbout import ModSlaveAboutWindow
from ModSlaveSettingsRTU import ModSlaveSettingsRTUWindow
from ModSlaveSettingsTCP import ModSlaveSettingsTCPWindow
from ModSlaveSettings import ModSlaveSettingsWindow
from ModSlaveMBData import ModSlaveMBData
from ModSlaveMBDataModel import ModSlaveMBDataModel
from ModSlaveBusMonitor import ModSlaveBusMonitorWindow

#modbus toolkit
import modbus_tk
import ModFactory as modFactory
import Utils

#-------------------------------------------------------------------------------
class ModSlaveMainWindow(QtWidgets.QMainWindow):
    """ Class wrapper for main window ui """

    def __init__(self):
        super(ModSlaveMainWindow,self).__init__()
        #init
        self.svr = None # Server hosting one or more slaves
        self._svr_args = []
        self.slv = None # Slave
        self._server_running = False
        self._heartbeat_timer = QtCore.QTimer(self)
        self._heartbeat_timer.setInterval(1000)
        self._heartbeat_timer.timeout.connect(self._check_server_health)
        self._coils = 10
        self._coils_start_addr = 0
        self._inputs = 10
        self._inputs_start_addr = 0
        self._input_regs = 10
        self._input_regs_start_addr = 0
        self._hold_regs = 10
        self._hold_regs_start_addr = 0
        self._time_interval = 2000 # interval for simulation in msec
        self._modbus_mode = 1 # 1:RTU, 2:TCP
        self._modbus_slave_ID = 1
        self._logging_level = 30 # warning level
        self._params_file_name = 'pyModSlave.ini'
        self._logger = logging.getLogger("modbus_tk")
        self._logger.setLevel(self._logging_level)
        self._setupUI()

    def _setupUI(self):
        #create window from ui
        self.ui=Ui_MainWindow()
        self.ui.setupUi(self)
        #setup toolbar
        self.ui.mainToolBar.addAction(self.ui.actionLoad_Session)
        self.ui.mainToolBar.addAction(self.ui.actionSave_Session)
        self.ui.mainToolBar.addAction(self.ui.actionConnect)
        self.ui.mainToolBar.addAction(self.ui.actionReset_Counters)
        self.ui.mainToolBar.addSeparator()
        self.ui.mainToolBar.addAction(self.ui.actionLog)
        self.ui.mainToolBar.addAction(self.ui.actionBus_Monitor)
        self.ui.mainToolBar.addAction(self.ui.actionHeaders)
        self.ui.mainToolBar.addSeparator()
        self.ui.mainToolBar.addAction(self.ui.actionSerial_RTU)
        self.ui.mainToolBar.addAction(self.ui.actionTCP)
        self.ui.mainToolBar.addAction(self.ui.actionSettings)
        self.ui.mainToolBar.addSeparator()
        self.ui.mainToolBar.addAction(self.ui.actionModbus_Manual)
        self.ui.mainToolBar.addAction(self.ui.actionAbout)
        self.ui.mainToolBar.addAction(self.ui.actionExit)
        #setup logging level submenu (Options > Log level)
        self._logging_level_menu = QtWidgets.QMenu("Log level", self.ui.menuOptions)
        self._logging_level_group = QtWidgets.QActionGroup(self)
        self._logging_level_group.setExclusive(True)
        self._logging_level_actions = {}
        for name, level in (("Disable", logging.NOTSET),
                            ("Critical", logging.CRITICAL),
                            ("Error", logging.ERROR),
                            ("Warning", logging.WARNING),
                            ("Info", logging.INFO),
                            ("Debug", logging.DEBUG)):
            action = QtWidgets.QAction(name, self)
            action.setCheckable(True)
            action.setChecked(level == self._logging_level)
            action.triggered.connect(lambda _checked=False, level=level: self._set_logging_level(level))
            self._logging_level_group.addAction(action)
            self._logging_level_menu.addAction(action)
            self._logging_level_actions[level] = action
        self.ui.menuOptions.addSeparator()
        self.ui.menuOptions.addAction(self._logging_level_menu.menuAction())
        #setup status bar
        pm = QtGui.QPixmap()
        self.status_ind = QtWidgets.QLabel(self.ui.centralWidget)
        self.status_ind.setFixedSize(16,16)
        self.status_ind.setPixmap(QtGui.QPixmap(':/img/bullet-red-16.png'))
        self.status_text = QtWidgets.QLabel(self.ui.centralWidget)
        self.status_packet_text = QtWidgets.QLabel(self.ui.centralWidget)
        self.status_packet_text.setStyleSheet("QLabel {color:blue;}")
        self.status_error_text = QtWidgets.QLabel(self.ui.centralWidget)
        self.status_error_text.setStyleSheet("QLabel {color:red;}")
        self.ui.statusBar.addWidget(self.status_ind)
        self.ui.statusBar.addWidget(self.status_text, 14)
        self.ui.statusBar.addWidget(self.status_packet_text, 14)
        self.ui.statusBar.addWidget(self.status_error_text, 14)
        #setup ui dialogs
        self._about_dlg = ModSlaveAboutWindow()
        self._settingsRTU_dlg = ModSlaveSettingsRTUWindow()
        self._settingsTCP_dlg = ModSlaveSettingsTCPWindow()
        self._settings_dlg = ModSlaveSettingsWindow()
        self._bus_monitor_dlg = ModSlaveBusMonitorWindow(self)
        #setup data controller
        self._mbdata_ctrl = ModSlaveMBData(self.ui)
        #signals-slots
        self.ui.actionLoad_Session.triggered.connect(self._load_session)
        self.ui.actionSave_Session.triggered.connect(self._save_session)
        self.ui.actionAbout.triggered.connect(self._about_dlg.show)
        self.ui.actionSerial_RTU.triggered.connect(self._settings_RTU_show)
        self.ui.actionTCP.triggered.connect(self._settings_TCP_show)
        self.ui.actionSettings.triggered.connect(self._settings_show)
        self.ui.actionBus_Monitor.triggered.connect(self._bus_monitor_show)
        self.ui.actionReset_Counters.triggered.connect(self._reset_counters)
        self.ui.actionLog.triggered.connect(self._open_log_file)
        self.ui.actionHeaders.triggered.connect(self._showHeaders)
        self.ui.actionModbus_Manual.triggered.connect(self._open_modbus_manual)
        self.ui.actionConnect.triggered.connect(self._start_stop)
        self.ui.cmbModbusMode.currentIndexChanged.connect(self._update_status_bar)
        self.ui.spInterval.valueChanged.connect(self._spInterval_value_changed)
        self._bus_monitor_dlg.update_counters.connect(self._update_counters)
        self.ui.cmbModbusMode.currentIndexChanged.connect(self._update_modbus_mode)
        #show window
        self._update_status_bar()
        self.show()

    def _settings_RTU_show(self):
        """open RTU settings dialog"""
        self._settingsRTU_dlg.ui.cmbPort.setEnabled(self.svr == None)
        self._settingsRTU_dlg.ui.cmbDev.setEnabled(self.svr == None)
        self._settingsRTU_dlg.ui.cmbBaud.setEnabled(self.svr == None)
        self._settingsRTU_dlg.ui.cmbDataBits.setEnabled(self.svr == None)
        self._settingsRTU_dlg.ui.cmbParity.setEnabled(self.svr == None)
        self._settingsRTU_dlg.ui.cmbStopBits.setEnabled(self.svr == None)
        self._settingsRTU_dlg.exec_()
        self._update_status_bar()

    def _settings_TCP_show(self):
        """open TCP settings dialog"""
        self._settingsTCP_dlg.ui.leIP.setEnabled(self.svr == None)
        self._settingsTCP_dlg.ui.leTCPPort.setEnabled(self.svr == None)
        self._settingsTCP_dlg.exec_()
        self._update_status_bar()

    def _settings_show(self):
        """open general settings dialog"""
        self._settings_dlg.ui.sbMaxNoOfBusMonitorLines.setEnabled(self.svr == None)
        self._settings_dlg.ui.sbSimMin.setEnabled(self.svr == None)
        self._settings_dlg.ui.sbSimMax.setEnabled(self.svr == None)
        self._settings_dlg.exec_()
        self._bus_monitor_dlg.set_max_no_of_bus_monitor_lines(self._settings_dlg.max_no_of_bus_monitor_lines)
        self._update_status_bar()

    def _set_logging_level(self, level):
        """apply user-selected logging level"""
        self._logging_level = level
        self._logger.setLevel(level)
        self._sync_logging_level_menu()
        self._logger.info("event=logging_level_changed outcome=ok level=%s", logging.getLevelName(level))

    def _sync_logging_level_menu(self):
        """check the action matching the current level (e.g. after loading .ini)"""
        for level, action in self._logging_level_actions.items():
            action.setChecked(level == self._logging_level)

    def _mbdata_show(self):
        """coils data dialog"""
        self._mbdata_dlg.show()

    def _bus_monitor_show(self):
        """coils data dialog"""
        self._bus_monitor_dlg.svr = self.svr
        self._bus_monitor_dlg.move(self.x() + self.width() + 20, self.y())
        self._bus_monitor_dlg.show()

    def _spInterval_value_changed(self,value):
        """sim interval value changed"""
        self._time_interval = value

    def _update_status_bar(self):
        """update status bar"""
        if (self.ui.cmbModbusMode.currentText() == "TCP"):#TCP server
            msg = "TCP : {0}:{1}".format(self._settingsTCP_dlg.tcp_ip,
                                        self._settingsTCP_dlg.tcp_port)
        elif (self.ui.cmbModbusMode.currentText() == "RTU"):#RTU server
            msg = "RTU : {0}, {1}, {2}, {3}, {4}".format(self._settingsRTU_dlg.rtu_port,
                                                    self._settingsRTU_dlg.baud_rate,
                                                    self._settingsRTU_dlg.byte_size,
                                                    self._settingsRTU_dlg.stop_bits,
                                                    self._settingsRTU_dlg.parity)
        self.status_text.setText(msg)
        if (self.svr != None and self._server_running and getattr(self.svr, "_thread", None) is not None and self.svr._thread.is_alive()):#server is running
            self.status_ind.setPixmap(QtGui.QPixmap(':/img/bullet-green-16.png'))
        else:#server is stopped
            self.status_ind.setPixmap(QtGui.QPixmap(':/img/bullet-red-16.png'))
        self._update_counters()

    def _check_server_health(self):
        """heartbeat: verify server thread liveness"""
        if (self.svr is None or not self._server_running):
            self._heartbeat_timer.stop()
            return
        try:
            alive = self.svr._thread.is_alive()
        except Exception:
            self._logger.exception("event=server_health_check_failed outcome=unexpected")
            alive = False
        if (not alive):
            self._logger.error("event=server_thread_lost outcome=failed reason=thread_not_running")
            self._server_running = False
            self._heartbeat_timer.stop()
            try:
                if self.slv is not None:
                    self.slv.stop_sim()
            except Exception:
                self._logger.exception("event=server_stop_failed outcome=unexpected component=slave_sim stage=cleanup")
            self.slv = None
            self.svr = None
            self.ui.actionConnect.setChecked(False)
            self._update_ui()
            self._update_status_bar()
            Utils.errorMessageBox("Server stopped unexpectedly")

    def _update_counters(self):
        """update packets - errors counters"""
        self.status_packet_text.setText('Packets : %d' % self._bus_monitor_dlg.packets)
        self.status_error_text.setText('Erros : %d' % self._bus_monitor_dlg.errors)

    def _showHeaders(self, value):
        """show/hide headers"""
        if (value):#show
            self.ui.tvCoilsData.horizontalHeader().show()
            self.ui.tvCoilsData.verticalHeader().show()
            self.ui.tvDiscreteInputsData.horizontalHeader().show()
            self.ui.tvDiscreteInputsData.verticalHeader().show()
            self.ui.tvInputRegistersData.horizontalHeader().show()
            self.ui.tvInputRegistersData.verticalHeader().show()
            self.ui.tvHoldingRegistersData.horizontalHeader().show()
            self.ui.tvHoldingRegistersData.verticalHeader().show()
        else:#hide
            self.ui.tvCoilsData.horizontalHeader().hide()
            self.ui.tvCoilsData.verticalHeader().hide()
            self.ui.tvDiscreteInputsData.horizontalHeader().hide()
            self.ui.tvDiscreteInputsData.verticalHeader().hide()
            self.ui.tvInputRegistersData.horizontalHeader().hide()
            self.ui.tvInputRegistersData.verticalHeader().hide()
            self.ui.tvHoldingRegistersData.horizontalHeader().hide()
            self.ui.tvHoldingRegistersData.verticalHeader().hide()

    def _update_ui(self):
        """update enable-disable status of ui components"""
        if (self.ui.actionConnect.isChecked()):#start
            self.ui.actionLoad_Session.setEnabled(False)
            self.ui.actionSave_Session.setEnabled(False)
            self.ui.cmbModbusMode.setEnabled(False)
            self.ui.sbSlaveID.setEnabled(False)
            self.ui.spInterval.setEnabled(False)
            self.ui.sbNoOfCoils.setEnabled(False)
            self.ui.sbCoilsStartAddr.setEnabled(False)
            self.ui.sbNoOfDigInputs.setEnabled(False)
            self.ui.sbDigInputsstartAddr.setEnabled(False)
            self.ui.sbNoOfHoldingRegs.setEnabled(False)
            self.ui.sbHoldingRegsStartAddr.setEnabled(False)
            self.ui.sbNoOfInputRegs.setEnabled(False)
            self.ui.sbInputRegsStartAddr.setEnabled(False)
            self.ui.chkSimCoils.setEnabled(True)
            self.ui.chkSimDisInputs.setEnabled(True)
            self.ui.chkSimHoldRegs.setEnabled(True)
            self.ui.chkSimInputRegs.setEnabled(True)
        else:#stop
            self.ui.actionLoad_Session.setEnabled(True)
            self.ui.actionSave_Session.setEnabled(True)
            self.ui.cmbModbusMode.setEnabled(True)
            self.ui.sbSlaveID.setEnabled(True)
            self.ui.spInterval.setEnabled(True)
            self.ui.sbNoOfCoils.setEnabled(True)
            self.ui.sbCoilsStartAddr.setEnabled(True)
            self.ui.sbNoOfDigInputs.setEnabled(True)
            self.ui.sbDigInputsstartAddr.setEnabled(True)
            self.ui.sbNoOfHoldingRegs.setEnabled(True)
            self.ui.sbHoldingRegsStartAddr.setEnabled(True)
            self.ui.sbNoOfInputRegs.setEnabled(True)
            self.ui.sbInputRegsStartAddr.setEnabled(True)
            self.ui.chkSimCoils.setEnabled(False)
            self.ui.chkSimDisInputs.setEnabled(False)
            self.ui.chkSimHoldRegs.setEnabled(False)
            self.ui.chkSimInputRegs.setEnabled(False)
            self.ui.chkSimCoils.setChecked(False)
            self.ui.chkSimDisInputs.setChecked(False)
            self.ui.chkSimHoldRegs.setChecked(False)
            self.ui.chkSimInputRegs.setChecked(False)
            _empty_model = self.coils_data_model = ModSlaveMBDataModel(0, 0, 0)
            self._mbdata_ctrl.set_data_models(_empty_model,_empty_model,_empty_model,_empty_model)

    def _start_stop(self):
        """start - stop server and slave"""
        self._reset_counters()
        del self._svr_args[:]#clear params
        svr_hooks = []
        if (self.ui.actionConnect.isChecked()):#start
            if (self.ui.cmbModbusMode.currentText() == "TCP"): # TCP server params
                self._logger.info("event=server_start_requested outcome=attempted transport=TCP host=%s port=%s",
                                  self._settingsTCP_dlg.tcp_ip, self._settingsTCP_dlg.tcp_port)
                self._svr_args.append("-tcp")
                self._svr_args.append(self._settingsTCP_dlg.tcp_port)
                self._svr_args.append(self._settingsTCP_dlg.tcp_ip)
            elif (self.ui.cmbModbusMode.currentText() == "RTU"): # RTU server params
                self._logger.info("event=server_start_requested outcome=attempted transport=RTU")
                self._svr_args.append("-rtu")
                if os.name == 'nt': #windows
                    self._svr_args.append("COM" + str(self._settingsRTU_dlg.rtu_port))
                else: #linux?
                    self._svr_args.append(self._settingsRTU_dlg.rtu_dev + str(self._settingsRTU_dlg.rtu_port))
                self._svr_args.append(self._settingsRTU_dlg.baud_rate)
                self._svr_args.append(self._settingsRTU_dlg.byte_size)
                self._svr_args.append(self._settingsRTU_dlg.parity[0])
                self._svr_args.append(self._settingsRTU_dlg.stop_bits)
            if (len(self._svr_args) > 0): # check for valid no of parameters
                # pre-flight validation
                try:
                    if (self.ui.cmbModbusMode.currentText() == "TCP"):
                        import socket
                        _ip = self._settingsTCP_dlg.tcp_ip
                        _ip = ".".join(str(int(x)) for x in _ip.split("."))
                        _port = int(self._settingsTCP_dlg.tcp_port)
                        _s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        _s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                        _s.bind((_ip, _port))
                        _s.close()
                    elif (self.ui.cmbModbusMode.currentText() == "RTU"):
                        import serial
                        if os.name == 'nt':
                            _port_name = "COM" + str(self._settingsRTU_dlg.rtu_port)
                        else:
                            _port_name = self._settingsRTU_dlg.rtu_dev + str(self._settingsRTU_dlg.rtu_port)
                        _serial = serial.Serial(port=_port_name, baudrate=int(self._settingsRTU_dlg.baud_rate),
                                               bytesize=int(self._settingsRTU_dlg.byte_size),
                                               parity=self._settingsRTU_dlg.parity[0],
                                               stopbits=float(self._settingsRTU_dlg.stop_bits), xonxoff=0)
                        _serial.close()
                except Exception as err:
                    self._logger.exception("event=server_start_failed outcome=failed stage=preflight transport=%s",
                                           self.ui.cmbModbusMode.currentText())
                    Utils.errorMessageBox("Fail to start server: {0}".format(err))
                    self.ui.actionConnect.setChecked(False)
                    self._update_ui()
                    self._update_status_bar()
                    return
                self.svr = modFactory.ModSvrFactory(self._svr_args)
                if (self.svr == None):#fail to build server
                    self._logger.error("event=server_start_failed outcome=failed stage=build transport=%s",
                                       self.ui.cmbModbusMode.currentText())
                    Utils.errorMessageBox("Fail to start server")
                    self.ui.actionConnect.setChecked(False)
                else:
                    try:
                        self.svr.start()
                        # verify thread actually started and stayed alive briefly
                        QtCore.QThread.msleep(200)
                        if not self.svr._thread.is_alive():
                            raise RuntimeError("Server thread terminated during startup")
                        self.slv = modFactory.ModSlave(self.svr, self.ui.sbSlaveID.value(),
                                                       self.ui.spInterval.value() / 1000.0,
                                                       self._settings_dlg.sim_min, self._settings_dlg.sim_max,
                                                       self.ui.sbCoilsStartAddr.value(), self.ui.sbNoOfCoils.value(),
                                                       self.ui.sbDigInputsstartAddr.value(), self.ui.sbNoOfDigInputs.value(),
                                                       self.ui.sbInputRegsStartAddr.value(), self.ui.sbNoOfInputRegs.value(),
                                                       self.ui.sbHoldingRegsStartAddr.value(), self.ui.sbNoOfHoldingRegs.value())
                        if (self.slv == None):#fail to build slave
                            raise RuntimeError("Fail to build slave")
                        self._mbdata_ctrl.set_data_models(self.slv.coils_data_model,
                                                         self.slv.dis_inputs_data_model,
                                                         self.slv.input_regs_data_model,
                                                         self.slv.hold_regs_data_model)
                        self.slv.start_sim()
                        self._server_running = True
                        self._heartbeat_timer.start()
                    except Exception as err:
                        self._logger.exception("event=server_start_failed outcome=failed stage=start transport=%s",
                                               self.ui.cmbModbusMode.currentText())
                        Utils.errorMessageBox("Fail to start server: {0}".format(err))
                        try:
                            if self.svr is not None:
                                self.svr.stop()
                        except Exception:
                            self._logger.exception("event=server_stop_failed outcome=unexpected component=server stage=cleanup")
                        self.svr = None
                        self.slv = None
                        self._server_running = False
                        self.ui.actionConnect.setChecked(False)
        else:#stop
            self._logger.info("event=server_stop_requested outcome=attempted")
            self._heartbeat_timer.stop()
            try:
                if self.slv is not None:
                    self.slv.stop_sim()
            except Exception:
                self._logger.exception("event=server_stop_failed outcome=unexpected component=slave_sim")
            try:
                if self.svr is not None:
                    self.svr.stop()
            except Exception:
                self._logger.exception("event=server_stop_failed outcome=unexpected component=server")
            self.slv = None
            self.svr = None
            self._server_running = False
        #update user interface
        self._update_ui()
        self._update_status_bar()

    def _load_params(self, fname):
        self._logger.info("event=params_load_requested outcome=attempted path=%s", fname)
        config_tcp_defaut = {'TCP_Port':'502', 'TCP_IP':'127.000.000.001'}
        if os.name == 'nt':  # windows
            config_rtu_defaut = {'RTU_Dev':'COM', 'RTU_Port':'0', 'Baud':'9600', 'DataBits':'8', 'StopBits':'1', 'Parity':'None'}
        else:  # linux?
            config_rtu_defaut = {'RTU_Dev': '/dev/ttyS', 'RTU_Port': '0', 'Baud': '9600', 'DataBits': '8', 'StopBits': '1', 'Parity': 'None'}
        config_var_defaut = {'Coils':'10', 'CoilsStartAddr':'0', 'DisInputs':'10', 'DisInputsStartAddr':'0',
                             'InputRegs':'10', 'InputRegsStartAddr':'0','HoldRegs':'10', 'HoldRegsStartAddr':'0',
                             'TimeInterval':'1000', 'MaxNoOfBusMonitorLines':'50', 'ModbusMode':'1', 'ModbusSlaveID':'1',
                             'LoggingLevel':'30', 'SimMin':'0', 'SimMax':'65535'}
        config_default = {}
        config_default.update(config_tcp_defaut)
        config_default.update(config_rtu_defaut)
        config_default.update(config_var_defaut)
        config = configparser.ConfigParser(config_default)
        if not(config.read(fname)):#if file does not exist exit
            self._logger.warning("event=params_load_failed outcome=degraded reason=file_not_found path=%s", fname)
            return
        #TCP Settings
        self._settingsTCP_dlg.tcp_port = config.getint('TCP', 'TCP_Port')
        self._settingsTCP_dlg.tcp_ip = config.get('TCP', 'TCP_IP')
        #RTU Settings
        self._settingsRTU_dlg.rtu_dev = config.get('RTU', 'RTU_Dev')
        self._settingsRTU_dlg.rtu_port = config.getint('RTU', 'RTU_Port')
        self._settingsRTU_dlg.baud_rate = config.getint('RTU', 'Baud')
        self._settingsRTU_dlg.byte_size = config.getint('RTU', 'DataBits')
        self._settingsRTU_dlg.stop_bits = config.get('RTU', 'StopBits')
        self._settingsRTU_dlg.parity = config.get('RTU', 'Parity')
        #Var Settings
        self._coils = config.getint('Var', 'Coils')
        self._coils_start_addr = config.getint('Var', 'CoilsStartAddr')
        self._inputs = config.getint('Var', 'DisInputs')
        self._inputs_start_addr = config.getint('Var', 'DisInputsStartAddr')
        self._input_regs = config.getint('Var', 'InputRegs')
        self._input_regs_start_addr = config.getint('Var', 'InputRegsStartAddr')
        self._hold_regs = config.getint('Var', 'HoldRegs')
        self._hold_regs_start_addr = config.getint('Var', 'HoldRegsStartAddr')
        self._time_interval = config.getint('Var', 'TimeInterval')
        self._settings_dlg.max_no_of_bus_monitor_lines = config.getint('Var', 'MaxNoOfBusMonitorLines')
        self._settings_dlg.sim_min = config.getint('Var', 'SimMin')
        self._settings_dlg.sim_max = config.getint('Var', 'SimMax')
        self._bus_monitor_dlg.set_max_no_of_bus_monitor_lines(self._settings_dlg.max_no_of_bus_monitor_lines)
        self._modbus_mode = config.getint('Var', 'ModbusMode')
        self._modbus_slave_ID = config.getint('Var', 'ModbusSlaveID')
        self._logging_level = config.getint('Var', 'LoggingLevel')
        self._logger.setLevel(self._logging_level)
        self._sync_logging_level_menu()
        #update ui
        self.ui.sbNoOfCoils.setValue(self._coils)
        self.ui.sbCoilsStartAddr.setValue(self._coils_start_addr)
        self.ui.sbNoOfDigInputs.setValue(self._inputs)
        self.ui.sbDigInputsstartAddr.setValue(self._inputs_start_addr)
        self.ui.sbNoOfHoldingRegs.setValue(self._hold_regs)
        self.ui.sbHoldingRegsStartAddr.setValue(self._hold_regs_start_addr)
        self.ui.sbNoOfInputRegs.setValue(self._input_regs)
        self.ui.sbInputRegsStartAddr.setValue(self._input_regs_start_addr)
        self.ui.spInterval.setValue(self._time_interval)
        self.ui.cmbModbusMode.setCurrentIndex(self._modbus_mode)
        self.ui.sbSlaveID.setValue(self._modbus_slave_ID)
        self._logger.info("event=params_loaded outcome=ok path=%s", fname)

    def _save_params(self, fname):
        self._logger.info("event=params_save_requested outcome=attempted path=%s", fname)
        #update params from ui
        self._coils = self.ui.sbNoOfCoils.value()
        self._coils_start_addr = self.ui.sbCoilsStartAddr.value()
        self._inputs = self.ui.sbNoOfDigInputs.value()
        self._inputs_start_addr = self.ui.sbDigInputsstartAddr.value()
        self._hold_regs = self.ui.sbNoOfHoldingRegs.value()
        self._hold_regs_start_addr = self.ui.sbHoldingRegsStartAddr.value()
        self._input_regs = self.ui.sbNoOfInputRegs.value()
        self._input_regs_start_addr = self.ui.sbInputRegsStartAddr.value()
        self._modbus_mode = self.ui.cmbModbusMode.currentIndex()
        self._modbus_slave_ID = self.ui.sbSlaveID.value()
        config = configparser.ConfigParser()
        #TCP Settings
        config.add_section('TCP')
        config.set('TCP','TCP_Port',str(self._settingsTCP_dlg.tcp_port))
        config.set('TCP','TCP_IP',self._settingsTCP_dlg.tcp_ip)
        #RTU Settings
        config.add_section('RTU')
        config.set('RTU','RTU_Dev', self._settingsRTU_dlg.rtu_dev)
        config.set('RTU','RTU_Port',str(self._settingsRTU_dlg.rtu_port))
        config.set('RTU','Baud',str(self._settingsRTU_dlg.baud_rate))
        config.set('RTU','DataBits',str(self._settingsRTU_dlg.byte_size))
        config.set('RTU','StopBits',str(self._settingsRTU_dlg.stop_bits))
        config.set('RTU','Parity',self._settingsRTU_dlg.parity)
        #Var Settings
        config.add_section('Var')
        config.set('Var','Coils',str(self._coils))
        config.set('Var','CoilsStartAddr',str(self._coils_start_addr))
        config.set('Var','DisInputs',str(self._inputs))
        config.set('Var','DisInputsStartAddr', str(self._inputs_start_addr))
        config.set('Var','InputRegs',str(self._input_regs))
        config.set('Var','InputRegsStartAddr', str(self._input_regs_start_addr))
        config.set('Var','HoldRegs',str(self._hold_regs))
        config.set('Var','HoldRegsStartAddr', str(self._hold_regs_start_addr))
        config.set('Var','TimeInterval', str(self._time_interval))
        config.set('Var','MaxNoOfBusMonitorLines', str(self._settings_dlg.max_no_of_bus_monitor_lines))
        config.set('Var','SimMin', str(self._settings_dlg.sim_min))
        config.set('Var','SimMax', str(self._settings_dlg.sim_max))
        config.set('Var','ModbusMode', str(self._modbus_mode))
        config.set('Var','ModbusSlaveID', str(self._modbus_slave_ID))
        config.set('Var','LoggingLevel', str(self._logging_level))
        #Save Settings
        try:
            with open(fname, 'w') as config_file:
                config.write(config_file)
        except OSError:
            self._logger.exception("event=params_save_failed outcome=failed path=%s", fname)
            return
        except Exception:
            self._logger.exception("event=params_save_failed outcome=unexpected path=%s", fname)
            return
        self._logger.info("event=params_saved outcome=ok path=%s", fname)

    def _load_session(self):
        cwd = os.getcwd()
        file_path = QtWidgets.QFileDialog.getOpenFileName(self, "Load Session file", cwd, "Session Files (*.ses);;All Files (*.*)")
        if (file_path[0] == ''):
            self._logger.debug("event=session_load_cancelled outcome=cancelled")
            return
        self._logger.info("event=session_load_requested outcome=attempted path=%s", file_path[0])
        self._load_params(os.path.abspath(file_path[0]))

    def _save_session(self):
        cwd = os.getcwd()
        file_path = QtWidgets.QFileDialog.getSaveFileName(self, "Save Session file", cwd, "Session Files (*.ses)")
        if (file_path[0] == ''):
            self._logger.debug("event=session_save_cancelled outcome=cancelled")
            return
        self._logger.info("event=session_save_requested outcome=attempted path=%s", file_path[0])
        self._save_params(os.path.abspath(file_path[0]))

    def _reset_counters(self):
        self._bus_monitor_dlg.reset_counters()

    def _update_modbus_mode(self, index):
        if (index == 0):# RTU
            self.ui.lblSlave.setText('Slave Addr')
            #self.ui.sbSlaveID.setVisible(True)
        elif (index == 1):# TCP
            self.ui.lblSlave.setText('Unit ID')
            #self.ui.sbSlaveID.setVisible(False)

    def _open_log_file(self):
        """open application log"""
        # Log file is created at runtime in working directory, not in bundle
        log_path = os.path.join(os.getcwd(), 'pyModSlave.log')
        if (not os.path.exists(log_path)):
            msg = "File 'pyModSlave.log' does not exist"
            self._logger.error("event=log_file_open_failed outcome=failed reason=file_not_found path=%s", log_path)
            Utils.errorMessageBox(msg)
            return
        try:
            if sys.platform.startswith('win'):
                os.startfile(log_path)
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', log_path])
            else:
                subprocess.Popen(['xdg-open', log_path])
        except OSError as oe:
            msg = "Error opening log file: %s" % oe
            self._logger.exception("event=log_file_open_failed outcome=failed path=%s", log_path)
            Utils.errorMessageBox(msg)
        except Exception as oe:
            msg = "Error opening log file: %s" % oe
            self._logger.exception("event=log_file_open_failed outcome=unexpected path=%s", log_path)
            Utils.errorMessageBox(msg)

    def _open_modbus_manual(self):
        """open modbus manual"""
        base_path = get_base_path()
        manual_path = os.path.join(base_path, 'ManModbus', 'index.html')
        if (not os.path.exists(manual_path)):
            msg = "Modbus Manual is missing"
            self._logger.error("event=manual_open_failed outcome=failed reason=file_not_found path=%s", manual_path)
            Utils.errorMessageBox(msg)
            return
        try:
            webbrowser.open_new_tab(manual_path)
        except OSError as oe:
            msg = "Cannot open Modbus Manual: %s" % oe
            self._logger.exception("event=manual_open_failed outcome=failed path=%s", manual_path)
            Utils.errorMessageBox(msg)
        except Exception as oe:
            msg = "Cannot open Modbus Manual: %s" % oe
            self._logger.exception("event=manual_open_failed outcome=unexpected path=%s", manual_path)
            Utils.errorMessageBox(msg)

    def showEvent(self,QShowEvent):
        """set values for controls"""
        self._load_params(self._params_file_name)
        self._update_status_bar()

    def closeEvent(self,QCloseEvent):
        """window is closing"""
        self._save_params(self._params_file_name)

#-------------------------------------------------------------------------------

#-------------------------------------------------------------------------------
def suppress_qt_warnings():
    os.environ["QT_DEVICE_PIXEL_RATIO"] = "0"
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    os.environ["QT_SCREEN_SCALE_FACTORS"] = "1"
    os.environ["QT_SCALE_FACTOR"] = "1"

def main():
    #qt dpi warnings
    suppress_qt_warnings()
    #logger
    logger = modbus_tk.utils.create_logger("console")
    Utils.set_up_logger_file(logger,'pyModSlave.log')
    #create qt application
    app=QtWidgets.QApplication(sys.argv)
    #load main window
    window=ModSlaveMainWindow()
    #application loop
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
#-------------------------------------------------------------------------------