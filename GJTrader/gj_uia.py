import re
import time
import logging
import sys
import os
import traceback

import pywinauto
from pywinauto.keyboard import send_keys

from gj_util import parser_banlance_file,input_text

logger = logging.getLogger(__name__)


class GJUIATOOL(object):
    def __init__(self,exe_path):
        self._exe_path = exe_path
        self._app = None
        self._chichang = None

    def connect(self):
        """
        登陆客户端
        """
        self._app = pywinauto.Application(backend='uia').connect(path=self._exe_path, timeout=10)

    
    def _check_chichang(self):
        main_window = self.app.top_window()

        # 点击工具栏
        logger.debug(f'点击持仓按钮......')
        button = main_window.child_window(title='持仓',control_type="Button")
        button.click_input()

        # 点击输出
        logger.debug(f'点击导出文件......')
        export_btn = main_window.child_window(title="输 出", auto_id="1151", control_type="Button")
        export_btn.set_focus()
        export_btn.click_input()
        export_file = main_window.child_window(auto_id="232", control_type="Edit").get_value()
        main_window.child_window(auto_id="1", control_type="Button").click()
        time.sleep(1)
        os.system("taskkill /f /im notepad.exe")
        logger.debug(f'导出文件位置：{export_file}')

        result = parser_banlance_file(export_file)
        logger.debug(f'文件解析结果：{result}')
        self._chichang = result
    
    @property
    def app(self):
        if self._app is None:
            self.connect()
        return self._app
    
    @property
    def balance(self):
        if self._chichang is None:
            self._check_chichang()
        return self._chichang['account_info']
    
    @property
    def position(self):
        if self._chichang is None:
            self._check_chichang()
        return self._chichang['positions']
    
    def reset(self):
        self._chichang = None

    def login_input(self,account, password):
        from gj_util import input_text_gui
        login_window = self.app.top_window()
        logger.debug(f'准备输入账户和密码......')
        login_window.child_window(auto_id="233", control_type="ComboBox").child_window(auto_id="1001", control_type="Edit").set_focus()
        input_text_gui(account)
        login_window.child_window(auto_id="234", control_type="Pane").set_focus()
        input_text_gui(password)
        logger.debug(f'账户和密码输入完成......')
        logger.debug(f'准备点击登录......')
        send_keys('{ENTER}')
        logger.debug(f'点击登录完成......')

    def ctrl_handle(self,auto_id,control_type,txt=None,title=None):
        main_window = self.app.top_window()
        logger.debug(f'执行操作：{(auto_id,control_type,txt,title)}')
        ctrl = main_window.child_window(auto_id=auto_id, control_type=control_type)
        ctrl.set_focus()
        if control_type in ("Edit","Pane") and txt:
            txt = str(txt) if not isinstance(txt,str) else txt
            input_text(txt)
            logger.debug(f'{title}: 已输入：{txt}')
        elif control_type in ("Button",):
            ctrl.click_input()
            logger.debug(f'{title}: 已点击....')
        logger.debug(f'操作完成.....{(auto_id,control_type,txt,title)}')
