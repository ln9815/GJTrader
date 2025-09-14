import re
import time
import logging
import sys
import os
import traceback

import pywinauto
from pywinauto.keyboard import send_keys
from dotenv import load_dotenv

from gj_win32 import GJWin32Backend
from gj_util import parser_banlance_file,input_text

logger = logging.getLogger(__name__)


class GJClientTrader(object):
    GJ_VERSION = 'V10.35'
    GJ_TITLE_LOGIN = f'国金太阳至强版经典款{GJ_VERSION}'
    GJ_TITLE_MAIN=f'{GJ_TITLE_LOGIN} .*'

    def __init__(self,user, password, exe_path,backend='uia'):
        self._user, self._password,self._exe_path,self._backend = user, password, exe_path,backend
        self._app = None
        self._main = None
        self._toolbar = None
        self._chichang = None
        self._win32 = None

    @property
    def app(self):
        return self._app
    
    @property
    def main(self):
        try:
            self._main = self._app.window(title_re=self.GJ_TITLE_MAIN).wait('visible')
            self._main.set_focus()
            return self._main
        except pywinauto.findwindows.ElementNotFoundError:
            self._main = None
            raise Exception('股票主窗口打开失败....')
        
    
    @property
    def balance(self):
        if self._chichang is None:
            self._check_chichang()
        result = self._chichang['account_info']
        logger.info(f'current position: {result}')
        return result
    
    @property
    def position(self):
        if self._chichang is None:
            self._check_chichang()
        result = self._chichang['positions']
        logger.info(f'current position: {result}')
        return result
    
    @property
    def win32(self):
        if self._win32 is None:
            self._win32 = GJWin32Backend(self._exe_path)
        return self._win32

    def reset(self):
        self._chichang = None

    def start(self):
        """
        登陆客户端
        """
        try:
            self._app = pywinauto.Application(backend='uia').connect(path=self._exe_path, timeout=5)
            try:
                self._main = self._app.window(title_re=self.GJ_TITLE_MAIN)
                self._main.set_focus()
                logger.debug(f'找到窗口: {self.GJ_TITLE_MAIN}. {self._exe_path}')
            except pywinauto.findwindows.ElementNotFoundError:
                logger.debug(f'进程找到，但窗口没找到... 现在杀死进程 {self._exe_path}')
                os.system(f'taskkill /f /im {os.path.basename(self._exe_path)}')
                logger.debug(f'杀死进程 {self._exe_path} 完成...')
                raise pywinauto.application.ProcessNotFoundError(f'进程找到，但窗口找到... 现在杀死进程 {self._exe_path}')
        except pywinauto.application.ProcessNotFoundError as e:
            self._app = pywinauto.Application(backend='uia').start(self._exe_path)
            logger.debug(f'客户端: {self._exe_path} 重新打开成功...')
            self._app.window(title=self.GJ_TITLE_LOGIN).wait("ready", timeout=30)
            self._login_input(self._user,self._password)
    
    def _connect_or_start_app(self):
        try:
            self._app = pywinauto.Application(backend='uia').connect(path=self._exe_path)
        except pywinauto.application.ProcessNotFoundError as e:
            self._app = pywinauto.Application(backend='uia').start(self._exe_path)
    
    def _ensure_main_window(self):
        login_window = self._app.window(title=self.GJ_TITLE_LOGIN)
        try:
            login_window.set_focus()
            logger.debug(f'找到登录窗口...开始登录....')
            self._login_input()
            self.wait(2)
        except pywinauto.findwindows.ElementNotFoundError:
            pass

        try:
            self._main = self._app.window(title_re=self.GJ_TITLE_MAIN)
            self._main.set_focus()
            logger.debug(f'找到窗口: {self.GJ_TITLE_MAIN}. {self._exe_path}')
            self.close_prompt_windows()
        except pywinauto.findwindows.ElementNotFoundError:
            logger.debug(f'进程找到，但窗口没找到... 现在杀死进程 {self._exe_path}')
            os.system(f'taskkill /f /im {os.path.basename(self._exe_path)}')
            logger.debug(f'杀死进程 {self._exe_path} 完成...')
            self._connect_or_start_app()
            self._ensure_main_window()
        


        # 关闭所有弹窗
        # self.close_pop_dialog()

    def _trade_input(self,action,security, price, amount):
        logger.info(f'开始执行：{action}....')
        action_map = {
            '普通买入': [('12005','Pane',security,'证券代码'), 
                        ('12006','Edit',price,'买入价格'), 
                        ('12007','Edit',amount,'买入数量'),
                        ('2010','Button',None,'买入下单'), 
                        ('7015','Button',None,'买入确认'), 
                        ],
            '普通卖出': [('12005','Pane',security,'证券代码'), 
                        ('12006','Edit',price,'买出价格'), 
                        ('12007','Edit',amount,'买出数量'),
                        ('2010','Button',None,'买出下单'), 
                        ('7015','Button',None,'买出确认'), 
                        ],
            '融资买入': [('313','Edit',security,'证券代码'), # 证券代码
                        ('314','Edit',price,'买入价格'), # 买入价格
                        ('315','Edit',amount,'买入数量'), # 买入数量
                        ('196','Button',None,'下单'), # 买入下单
                        ('7015','Button',None,'买入确认'), # 买入确认
                        ],
            }
        for ac in action_map[action]:
            self._ctrl_handle(*ac)
        message = self.win32.get_dailoag_message()
        if '失败' in message:
            result = {'action': f'{action}...{(security, price, amount)}',
                      'result': 'failed' ,
                      'message': message}
        else:
            result = {'action': f'{action}...{(security, price, amount)}',
                      'result': 'success' ,
                      'message': message}
            self.reset()
        logger.info(result)
        return result

    def buy(self, security, price, amount):
        # 买入股票
        logger.debug('开始买入股票')
        self._switch_left_menus('\\普通买入')
        return self._trade_input('普通买入',security, price, amount)
    
    def buy_margin(self, security, price, amount):
        logger.debug('开始融资买入')
        self._switch_left_menus('\\融资买入')
        return self._trade_input('融资买入',security, price, amount)

    def sell(self, security, price, amount):
        # 买入股票
        logger.debug('开始普通卖出')
        self._switch_left_menus('\\普通卖出')
        return self._trade_input('普通卖出',security, price, amount)
    
    
    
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

    
    def _login_input(self):
        from gj_util import input_text_gui
        # login_window = self._app.window(title=self.GJ_TITLE_LOGIN).wait('visible',timeout=10)
        login_window = self._app.top_window()
        logger.debug(f'准备输入账户和密码......')
        login_window.child_window(auto_id="233", control_type="ComboBox").child_window(auto_id="1001", control_type="Edit").set_focus()
        input_text_gui(self._user)
        login_window.child_window(auto_id="234", control_type="Pane").set_focus()
        input_text_gui(self._password)
        logger.debug(f'账户和密码输入完成......')
        logger.debug(f'准备点击登录......')
        send_keys('{ENTER}')
        logger.debug(f'点击登录完成......')

    def _ctrl_handle(self,auto_id,control_type,txt=None,title=None):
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
    
    
    def close_pop_dialog(self):
        for w in self._app.windows():
            logger.debug(f'{type(w)},{type(self._main.wrapper_object())}')
            if w != self._main.wrapper_object():
                w.close()

    def close_prompt_windows(self):
        '''
        关闭所有弹出框
        '''
        for dialog in self._main.children(class_name="#32770"):
            logger.debug(f'准备关闭弹出对话框： {dialog.texts()}')
            for control in dialog.children():
                logger.debug(f'{type(control),control.window_text()}')
                if isinstance(control,pywinauto.controls.uia_controls.ButtonWrapper) and control.window_text() in ('关闭','确认','取消'):        
                    control.set_focus()
                    control.click_input()
    
    def _switch_left_menus(self, path, sleep=0.2):
        '''
        path = '\\查询\\资金股份查询'
        path = '\\普通买入'
        '''
        self.close_prompt_windows()
        logger.debug(f'准备点击左侧菜单：{path}')
        tree_view = self._main.child_window(class_name="SysTreeView32")
        tree_item = tree_view.get_item(path)
        tree_item.select()
        tree_item.click_input()
        logger.debug(f'左侧菜单：{path} 已点击....')
    
    def wait(self,sleep=0.2):
        time.sleep(sleep)

class Singleton:
    _instance = None

    def __new__(cls, *args, **kwargs):
        """防止直接实例化"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls):
        """获取单例实例（类方法版本）"""
        if cls._instance is None:
            cls._initialize_instance()
        return cls._instance

    @classmethod
    def _initialize_instance(cls):
        """初始化实例"""
        try:
            # 加载环境变量
            load_dotenv()
            account = os.getenv('ACCOUNT')
            password = os.getenv('PASSWORD')
            exe_path = os.getenv('EXE_PATH')
            backend = os.getenv('BACKEND')
            
            # 验证必要的环境变量
            if not all([account, password, exe_path]):
                raise ValueError("Missing required environment variables: ACCOUNT, PASSWORD, or EXE_PATH")
            
            # 创建实例
            cls._instance = GJClientTrader(account, password, exe_path, backend=backend)
            if cls._instance._app is None:
                cls._instance._connect_or_start_app()
            
            if cls._instance._main is None:
                cls._instance._ensure_main_window()

            logger.info("Singleton instance initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize singleton instance: {e}")
            raise

    @classmethod
    def reset_instance(cls):
        """重置单例实例（用于测试或重新初始化）"""
        cls._instance = None
        logger.info("Singleton instance reset")

get_instance = Singleton.get_instance
        

if __name__ == '__main__':
    from dotenv import load_dotenv
    from gj_util import setup_logging
    import os

    # from pywinauto.timings import Timings
    # Timings.fast()

    setup_logging('gj.log')
    user = get_instance()
    # user.close_pop_dialog()
    # user.close_prompt_windows()
    user.buy('000001',6.62,100)
    # print(user.balance)
    # print(user.position)
    # user.sell('000001',6.62,100)


        
