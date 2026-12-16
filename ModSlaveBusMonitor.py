#-------------------------------------------------------------------------------
# Name:        ModSlaveBusMonitor
# Purpose:
#
# Author:      elbar
#
# Created:     04/07/2013
# Copyright:   (c) elbar 2013
# Licence:     <your licence>
#-------------------------------------------------------------------------------
#!/usr/bin/env python

import os
import codecs
from PyQt5 import QtCore,QtWidgets

from Ui_busmonitor import Ui_BusMonitor
import datetime as dt
import Utils

import logging
from modbus_tk.hooks import install_hook

#Hooks
SLAVE_HOOKS = ("modbus.Slave.on_exception",)
SERVER_TCP_HOOKS = ("modbus_tcp.TcpServer.after_recv", "modbus_tcp.TcpServer.before_send")
SERVER_RTU_HOOKS = ("modbus_rtu.RtuServer.after_read", "modbus_rtu.RtuServer.before_write")

#-------------------------------------------------------------------------------
class ModSlaveBusMonitorWindow(QtWidgets.QMainWindow):
    """ Class wrapper for modbus data """
    # setup signals
    update_counters = QtCore.pyqtSignal()

    def __init__(self, parent):
        super(ModSlaveBusMonitorWindow,self).__init__(parent)
        self._logger = logging.getLogger("modbus_tk")
        self._model = QtCore.QStringListModel()
        self._string_list = []
        self._max_no_of_bus_monitor_lines = 50
        self.packets = 0
        self.errors = 0
        self.svr = None
        #setup UI
        self.setupUI()
        self.ui.lstRawData.setModel(self._model)
        #install hooks
        install_hook(SERVER_RTU_HOOKS[0], self._req_rtu_data)
        install_hook(SERVER_RTU_HOOKS[1], self._resp_rtu_data)
        install_hook(SERVER_TCP_HOOKS[0], self._req_tcp_data)
        install_hook(SERVER_TCP_HOOKS[1], self._resp_tcp_data)
        install_hook(SLAVE_HOOKS[0], self._error_data)

    def setupUI(self):
        #create window from ui
        self.ui=Ui_BusMonitor()
        self.ui.setupUi(self)
        #setup toolbar
        self.ui.toolBar.addAction(self.ui.actionSave)
        self.ui.toolBar.addAction(self.ui.actionClear)
        self.ui.toolBar.addAction(self.ui.actionExit)
        #signals-slots
        self.ui.actionSave.triggered.connect(self._save)
        self.ui.actionClear.triggered.connect(self._clear)
        self.ui.actionExit.triggered.connect(self.close)
        self.ui.lstRawData.activated.connect(self._selected_row)
        self.ui.lstRawData.clicked.connect(self._selected_row)

    def set_max_no_of_bus_monitor_lines(self, n):
        self._max_no_of_bus_monitor_lines = n

    def _add_line(self, line):
        if (len(self._string_list) >= self._max_no_of_bus_monitor_lines):
            del self._string_list[0]
        self._string_list.append(line)
        self._model.setStringList(self._string_list)

    def _line_preview(self, line):
        return str(line).replace('\n', ' ').replace('\r', ' ')[:80]

    def _log_parse_failure(self, data, transport, direction, reason, unexpected=False):
        if unexpected:
            self._logger.exception("event=bus_monitor_parse_failed outcome=unexpected transport=%s direction=%s reason=%s line_len=%d line_preview=%r",
                                   transport, direction, reason, len(str(data)), self._line_preview(data))
        else:
            self._logger.warning("event=bus_monitor_parse_failed outcome=degraded transport=%s direction=%s reason=%s line_len=%d line_preview=%r",
                                 transport, direction, reason, len(str(data)), self._line_preview(data))

    def _save(self):
        cwd = os.getcwd()
        dialog_result = QtWidgets.QFileDialog.getSaveFileName(self, 'Save File As...',
                    cwd,
                    'Text (*.txt)', 'Text (*.txt)', QtWidgets.QFileDialog.DontConfirmOverwrite)
        file_path = dialog_result[0] if isinstance(dialog_result, (tuple, list)) else dialog_result
        if not file_path:
            self._logger.debug("event=bus_monitor_save_cancelled outcome=cancelled")
            return
        native_path = QtCore.QDir.toNativeSeparators(file_path)
        try:
            with open(native_path, 'w') as f:
                f.writelines(['%s\n' % str(line) for line in self._string_list])
        except OSError:
            self._logger.exception("event=bus_monitor_save_failed outcome=failed path=%s lines=%d",
                                   native_path, len(self._string_list))
            Utils.errorMessageBox('Error! Cannot Save Data')
            return
        except Exception:
            self._logger.exception("event=bus_monitor_save_failed outcome=unexpected path=%s lines=%d",
                                   native_path, len(self._string_list))
            Utils.errorMessageBox('Error! Cannot Save Data')
            return
        self._logger.info("event=bus_monitor_save_succeeded outcome=ok path=%s lines=%d",
                          native_path, len(self._string_list))

    def _clear(self):
        self._string_list.clear()
        self._model.setStringList(self._string_list)
        self.ui.txtPDU.clear()

    def _req_rtu_data(self, data):
        self.packets += 1
        self.update_counters.emit()
        if (self.isVisible()):
            try:
                dt_now = dt.datetime.now()
                req = str(codecs.encode(data[1], 'hex').decode('ascii'))
                self._add_line("[RTU]>Rx > %s:%03d - %s" % (dt_now.strftime('%H:%M:%S'), int(dt_now.microsecond/1000), self._format_data(req.upper())))
            except Exception:
                self._logger.exception("event=bus_monitor_hook_failed outcome=unexpected hook=modbus_rtu.RtuServer.after_read transport=RTU direction=Rx payload_type=%s",
                                       type(data).__name__)

    def _resp_rtu_data(self, data):
        if (self.isVisible()):
            try:
                dt_now = dt.datetime.now()
                resp = str(codecs.encode(data[1], 'hex').decode('ascii'))
                self._add_line("[RTU]>Tx > %s:%03d - %s" % (dt_now.strftime('%H:%M:%S'), int(dt_now.microsecond/1000), self._format_data(resp.upper())))
            except Exception:
                self._logger.exception("event=bus_monitor_hook_failed outcome=unexpected hook=modbus_rtu.RtuServer.before_write transport=RTU direction=Tx payload_type=%s",
                                       type(data).__name__)

    def _req_tcp_data(self, data):
        self.packets += 1
        self.update_counters.emit()
        if (self.isVisible()):
            try:
                dt_now = dt.datetime.now()
                req = str(codecs.encode(data[2], 'hex').decode('ascii'))
                self._add_line("[TCP]>Rx > %s:%03d - %s" % (dt_now.strftime('%H:%M:%S'), int(dt_now.microsecond/1000), self._format_data(req.upper())))
            except Exception:
                self._logger.exception("event=bus_monitor_hook_failed outcome=unexpected hook=modbus_tcp.TcpServer.after_recv transport=TCP direction=Rx payload_type=%s",
                                       type(data).__name__)

    def _resp_tcp_data(self, data):
        if (self.isVisible()):
            try:
                dt_now = dt.datetime.now()
                resp = str(codecs.encode(data[2], 'hex').decode('ascii'))
                self._add_line("[TCP]>Tx > %s:%03d - %s" % (dt_now.strftime('%H:%M:%S'), int(dt_now.microsecond/1000), self._format_data(resp.upper())))
            except Exception:
                self._logger.exception("event=bus_monitor_hook_failed outcome=unexpected hook=modbus_tcp.TcpServer.before_send transport=TCP direction=Tx payload_type=%s",
                                       type(data).__name__)

    def _error_data(self, data):
        self.errors += 1
        self.update_counters.emit()
        try:
            slave_obj = data[0]
            function_code = data[1]
            msg = data[2]
        except (TypeError, IndexError):
            self._logger.exception("event=bus_monitor_hook_failed outcome=unexpected hook=modbus.Slave.on_exception payload_type=%s",
                                   type(data).__name__)
            return
        slave_id = getattr(slave_obj, '_id', slave_obj)
        try:
            exception_code = msg.get_exception_code()
        except AttributeError:
            exception_code = 'unknown'
        self._logger.warning("event=slave_exception outcome=rejected slave_id=%s function_code=%s exception_code=%s exception_type=%s",
                             slave_id, function_code, exception_code, type(msg).__name__)
        if (self.isVisible()):
            dt_now = dt.datetime.now()
            self._add_line("Sys > %s:%03d : Slave %s - %s" % (dt_now.strftime('%H:%M:%S'), int(dt_now.microsecond/1000), slave_id, msg))

    def _format_data(self, data):
        fmt_data = ''
        for i in range(0, len(data), 2):
            fmt_data += (data[i:i+2] + ' ')
        return fmt_data

    def reset_counters(self):
        self._logger.debug("event=bus_monitor_counters_reset outcome=ok packets=%d errors=%d",
                           self.packets, self.errors)
        self.packets = 0
        self.errors = 0
        self.update_counters.emit()

    def _selected_row(self, sel):
        if sel is None:
            self._logger.debug("event=bus_monitor_selection_empty outcome=skipped")
            return
        data = sel.data()
        if data is None:
            self._logger.debug("event=bus_monitor_selection_empty outcome=skipped")
            return
        data = str(data)
        if ('Sys' in data):
            self._parse_Sys_Msg(data)
        elif ('Tx' in data):
            self._parse_Tx_Msg(data)
        elif ('Rx' in data):
            self._parse_Rx_Msg(data)
        else:
            self._log_parse_failure(data, 'unknown', 'unknown', 'unrecognized_line_type')
            self.ui.txtPDU.setPlainText('Error! Cannot parse Message')

    def _parse_Tx_Msg(self, data):
        self.ui.txtPDU.setPlainText('Type : Tx Message')
        data = str(data)
        if ('RTU' in data):
            transport = 'RTU'
        elif ('TCP' in data):
            transport = 'TCP'
        else:
            transport = 'unknown'
        try :
            msg = data.split('>')
            pdu = msg[2].split(' - ')
            self.ui.txtPDU.appendPlainText('TimeStamp : %s' % pdu[0].strip())
            mb_data = pdu[1].replace(' ', '')
            if (transport == 'RTU'):
                self._parse_Tx_pdu('Slave Addr', mb_data[:-4])
                self.ui.txtPDU.appendPlainText('CRC : %s' % mb_data[-4:])
            elif (transport == 'TCP'):
                self.ui.txtPDU.appendPlainText('Transaction ID  : %s' % mb_data[0:4])
                self.ui.txtPDU.appendPlainText('Protocol ID  : %s' % mb_data[4:8])
                self.ui.txtPDU.appendPlainText('Length  : %s' % mb_data[8:12])
                self._parse_Tx_pdu('Unit ID', mb_data[12:])
            else :
                self._log_parse_failure(data, transport, 'Tx', 'unknown_transport')
                self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')
        except (IndexError, ValueError, TypeError) as exc:
            self._log_parse_failure(data, transport, 'Tx', type(exc).__name__)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')
        except Exception:
            self._log_parse_failure(data, transport, 'Tx', 'unexpected', unexpected=True)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')

    def _parse_Tx_pdu(self, slave, pdu):
        transport = 'RTU' if slave == 'Slave Addr' else ('TCP' if slave == 'Unit ID' else 'unknown')
        try :
            self.ui.txtPDU.appendPlainText(slave + ' : %s' % pdu[:2])
            fc = int(pdu[2:4], 16)
            if (fc > 128): #Modbus error
                self._logger.debug("event=bus_monitor_protocol_exception outcome=displayed direction=Tx function_code=%s exception_code=%s",
                                   pdu[2:4], pdu[4:6])
                self.ui.txtPDU.appendPlainText('Function Code [80 + Rx Function Code] : %s' % pdu[2:4])
                self.ui.txtPDU.appendPlainText('Exception Code : %s' % pdu[4:6])
            elif (fc <= 4): # Read
                self.ui.txtPDU.appendPlainText('Function Code : %s' % pdu[2:4])
                self.ui.txtPDU.appendPlainText('Byte Count : %s' % pdu[4:6])
                self.ui.txtPDU.appendPlainText('Register Values : %s' % pdu[6:])
            elif (fc >= 5 and fc <= 6): # Write
                self.ui.txtPDU.appendPlainText('Function Code : %s' % pdu[2:4])
                self.ui.txtPDU.appendPlainText('Starting Address : %s' % pdu[4:8])
                self.ui.txtPDU.appendPlainText('Output Value : %s' % pdu[8:])
            elif (fc >= 15 and fc <= 16): # Write Multiple
                self.ui.txtPDU.appendPlainText('Function Code : %s' % pdu[2:4])
                self.ui.txtPDU.appendPlainText('Starting Address : %s' % pdu[4:8])
                self.ui.txtPDU.appendPlainText('Quantity of Registers : %s' % pdu[8:])
            else:
                self._logger.debug("event=bus_monitor_parse_unsupported_fc outcome=skipped direction=Tx function_code=%s",
                                   pdu[2:4])
        except (IndexError, ValueError, TypeError) as exc:
            self._log_parse_failure(pdu, transport, 'Tx', type(exc).__name__)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse PDU')
        except Exception:
            self._log_parse_failure(pdu, transport, 'Tx', 'unexpected', unexpected=True)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse PDU')

    def _parse_Rx_Msg(self, data):
        self.ui.txtPDU.setPlainText('Type : Rx Message')
        data = str(data)
        if ('RTU' in data):
            transport = 'RTU'
        elif ('TCP' in data):
            transport = 'TCP'
        else:
            transport = 'unknown'
        try :
            msg = data.split('>')
            pdu = msg[2].split(' - ')
            self.ui.txtPDU.appendPlainText('TimeStamp : %s' % pdu[0].strip())
            mb_data = pdu[1].replace(' ', '')
            if (transport == 'RTU'):
                self._parse_Rx_pdu('Slave Addr', mb_data[:-4])
                self.ui.txtPDU.appendPlainText('CRC : %s' % mb_data[-4:])
            elif (transport == 'TCP'):
                self.ui.txtPDU.appendPlainText('Transaction ID  : %s' % mb_data[0:4])
                self.ui.txtPDU.appendPlainText('Protocol ID  : %s' % mb_data[4:8])
                self.ui.txtPDU.appendPlainText('Length  : %s' % mb_data[8:12])
                self._parse_Rx_pdu('Unit ID', mb_data[12:])
            else :
                self._log_parse_failure(data, transport, 'Rx', 'unknown_transport')
                self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')
        except (IndexError, ValueError, TypeError) as exc:
            self._log_parse_failure(data, transport, 'Rx', type(exc).__name__)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')
        except Exception:
            self._log_parse_failure(data, transport, 'Rx', 'unexpected', unexpected=True)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')

    def _parse_Rx_pdu(self, slave, pdu):
        transport = 'RTU' if slave == 'Slave Addr' else ('TCP' if slave == 'Unit ID' else 'unknown')
        try :
            self.ui.txtPDU.appendPlainText(slave + ' : %s' % pdu[:2])
            self.ui.txtPDU.appendPlainText('Function Code : %s' % pdu[2:4])
            self.ui.txtPDU.appendPlainText('Starting Address : %s' % pdu[4:8])
            fc = int(pdu[2:4], 16)
            if (fc <= 4): # Read
                self.ui.txtPDU.appendPlainText('Quantity of Registers : %s' % pdu[8:12])
            elif (fc >= 5 and fc <= 6): # Write
                self.ui.txtPDU.appendPlainText('Output Value : %s' % pdu[8:12])
            elif (fc >= 15 and fc <= 16): # Write Multiple
                self.ui.txtPDU.appendPlainText('Quantity of Registers : %s' % pdu[8:12])
                self.ui.txtPDU.appendPlainText('Byte Count : %s' % pdu[12:14])
                self.ui.txtPDU.appendPlainText('Output Values : %s' % pdu[14:])
            else:
                self._logger.debug("event=bus_monitor_parse_unsupported_fc outcome=skipped direction=Rx function_code=%s",
                                   pdu[2:4])
        except (IndexError, ValueError, TypeError) as exc:
            self._log_parse_failure(pdu, transport, 'Rx', type(exc).__name__)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse PDU')
        except Exception:
            self._log_parse_failure(pdu, transport, 'Rx', 'unexpected', unexpected=True)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse PDU')

    def _parse_Sys_Msg(self, data):
        self.ui.txtPDU.setPlainText('Type : System Message')
        try :
            msg = data.split('>')
            pdu = msg[1].split(' : ')
            self.ui.txtPDU.appendPlainText('TimeStamp : %s' % pdu[0].strip())
            self.ui.txtPDU.appendPlainText('Message : %s' % pdu[1].strip())
        except (IndexError, ValueError, TypeError, AttributeError) as exc:
            self._log_parse_failure(data, 'SYS', 'Sys', type(exc).__name__)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')
        except Exception:
            self._log_parse_failure(data, 'SYS', 'Sys', 'unexpected', unexpected=True)
            self.ui.txtPDU.appendPlainText('Error! Cannot parse Message')

    def showEvent(self,QShowEvent):
        pass

    def closeEvent(self,QCloseEvent):
        self._clear()

    #-------------------------------------------------------------------------------