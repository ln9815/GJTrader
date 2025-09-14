import re
import time
import logging
import sys
import os
import traceback
import locale
import pywinauto
from pywinauto.keyboard import send_keys

from gj_util import parser_banlance_file,input_text
from gj_balance import GJBanlance

locale.getpreferredencoding = lambda: "utf-8"
logger = logging.getLogger(__name__)


class GJClientTrader(object):
    GJ_TITLE='国金太阳至强版经典款V10.35.*'
    TILE = '国金太阳经典版'

    def __init__(self,user, password, exe_path):
        self._user, self._password,self._exe_path = user, password, exe_path
        self._app = None
        self._main = None
        self._toolbar = None
        self._chichang = None
        self._balance_instance = None

    @property
    def app(self):
        return self._app
    
    @property
    def main(self):
        return self._main
    
    @property
    def toolbar(self):
        return self._toolbar
    

    def login(self):
        """
        登陆客户端
        """
        try:
            self._app = pywinauto.Application(backend="win32").connect(path=self._exe_path, timeout=10)
            try:
                self._main = self._app.window(title_re=self.GJ_TITLE)
                self._main.set_focus()
                logger.debug(f'找到窗口: {self.GJ_TITLE}. {self._exe_path}')
            except pywinauto.findwindows.ElementNotFoundError:
                logger.debug(f'进程找到，但窗口没找到... 现在杀死进程 {self._exe_path}')
                os.system(f'taskkill /f /im {os.path.basename(self._exe_path)}')
                logger.debug(f'杀死进程 {self._exe_path} 完成...')
                raise pywinauto.application.ProcessNotFoundError(f'进程找到，但窗口找到... 现在杀死进程 {self._exe_path}')
        except pywinauto.application.ProcessNotFoundError as e:
            self._app = pywinauto.Application(backend="uia").start(self._exe_path)
            logger.debug(f'客户端: {self._exe_path} 重新打开成功...')

            self._app.window(title_re=self.GJ_TITLE).wait("ready")
            login_window = self._app.window(title_re=self.GJ_TITLE)
            login_window.set_focus()
            
            logger.debug(f'准备输入账户和密码......')
            login_window.child_window(auto_id="233", control_type="ComboBox").child_window(auto_id="1001", control_type="Edit").set_focus()
            input_text(self._user)
            login_window.child_window(auto_id="234", control_type="Pane").set_focus()
            input_text(self._password)
            logger.debug(f'账户和密码输入完成......')

            logger.debug(f'准备点击登录......')
            send_keys('{ENTER}')
            logger.debug(f'点击登录完成......')
            
            logger.debug(f'准备关闭所有弹出对话框.....')

            self._app = pywinauto.Application().connect(
                path=self._exe_path, timeout=10
            )
            self._main = self._app.window(title_re=self.GJ_TITLE)
        
        self._main.set_focus()
        if self._balance_instance is None:
            self._balance_instance = GJBanlance(self._exe_path)
        # 关闭所有弹窗
        # self._close_pop_up_dailog()
        # print(self.app.top_window().window_text())
        # self.app.top_window().print_control_identifiers(depth=None, filename='identifiers_top_window.txt')
        # self._main.print_control_identifiers(depth=None, filename='identifiers_main_window.txt')
        # print(len(self._app.windows(visible_only=True)))

        #self.close_pop_dialog()
        #self.close_prompt_windows()
        # for index, window in enumerate(self._app.windows(visible_only=True)):
        #     # print(window.window_text())
        #     print('\n', type(window),dir(window))
        #     window.close()
        #     #window.dump_tree(depth=None, filename=f'identifiers_{index}.txt')

    
    def close_pop_dialog(self):
        try:
            for index, window in enumerate(self._app.windows(visible_only=True)):
                logger.debug(f'dailog {index}: {window.handle}')
                if window.handle != self._main.handle:
                    logger.debug(f'close dailog {index}: {window.handle}')
                    window.close()
        except (
                pywinauto.findwindows.ElementNotFoundError,
                RuntimeError,
        ) as ex:
            pass
        
    def close_prompt_windows(self):
        for index,window in enumerate(self._main.children(class_name="#32770", visible_only=True)):
            title = window.window_text()
            logger.debug(f'window {index}: {window.handle}')
            if window.handle != self._main.handle:
                try:
                    logger.debug(f'close window:{window.handle}')
                    window.close()
                except pywinauto.timings.TimeoutError:
                    pass

    def refresh(self):
        try:
            self._toolbar_select('刷新')
            self._close_pop_up_dailog()
        except:
            self.login()
            
    
    def _toolbar_select(self,btn_name):
        # 关闭所有弹出对话框
        self._main.set_focus()

        hwnd = 0x0015168A  # 从控件信息中获取的句柄
    
        # 创建控件包装器
        ctrl = pywinauto.controls.hwndwrapper.HwndWrapper(hwnd)
        ctrl.click()

        # # 点击工具栏
        # logger.debug(f'点击工具栏 {btn_name}......')
        # toolbar = self._main.child_window(class_name="MHPToolBar")
        # toolbar.print_control_identifiers()
        # button = toolbar.child_window(title=btn_name,class_name="MHPToolBar")

#         How found:	Mouse move (1397,398)
# 	hwnd=0x0015168A 32bit class="MHPToolBar" style=0x56000100 ex=0x0
# ChildId:	0
# Interfaces:	
# Impl:	Remote native IAccessible
# Name:	"成交"
        # button.wait("exists enabled visible ready")
        # button.click_input()
        # logger.debug(f'工具栏 {btn_name} 点击完成......')

    
    def _check_balance(self):
        self._toolbar_select('持仓')

        # 点击输出
        logger.debug(f'点击导出文件......')
        export_btn = self._main.child_window(title="输 出", auto_id="1151", control_type="Button")
        export_btn.click()
        export_file = self._main.child_window(auto_id="232", control_type="Edit").get_value()
        self._main.child_window(auto_id="1", control_type="Button").click()
        time.sleep(1)
        os.system("taskkill /f /im notepad.exe")
        logger.debug(f'导出文件位置：{export_file}')

        result = parser_banlance_file(export_file)
        logger.debug(f'文件解析结果：{result}')

        self._chichang = result


    @property
    def balance(self):
        if self._chichang is None:
            self._check_balance()
        return self._chichang['account_info']
    
    @property
    def position(self):
        if self._chichang is None:
            self._check_balance()
        return self._chichang['positions']
    
    
    def buy(self, security, price, amount):
        # 买入股票
        self._toolbar_select('普通买入')

        # 股票代码
        logger.debug(f'开始输入股票代码：{security}')
        trade_code = self._main.child_window(auto_id="12005", control_type="Pane")
        trade_code.click_input()
        trade_code.type_keys(security)

        # 买入价格
        logger.debug(f'开始输入股票价格：{price}')
        buy_price_edit = self._main.child_window(auto_id="12006", control_type="Edit")
        buy_price_edit.set_focus()  
        buy_price_edit.set_text(price)

        # 买入数量
        logger.debug(f'开始输入股票数量：{amount}')
        buy_qty_edit = self._main.child_window(auto_id="12007", control_type="Edit")
        buy_qty_edit.set_focus() 
        buy_qty_edit.set_text(amount)

        logger.debug(f'点击买入下单：{security}')
        self._main.child_window(title="买入下单", auto_id="2010", control_type="Button").click_input()

        logger.debug(f'买入确认：{security}')
        self._main.child_window(title="买入确认", auto_id="7015", control_type="Button").click_input()

        
        self._main.child_window(title="确认", auto_id="7015", control_type="Button").click_input()
        # erro_confirm = self._main.child_window(title="确认", auto_id="7015", control_type="Button")
        # if erro_confirm.exists():
        #     logger.debug(f'下单不成功：{security}')
        #     erro_confirm.click_input()
        #     return {'result': 'failed', 'message': f'买入股票{security} 下单出错....'}

        # 重置持仓数据
        logger.debug(f'置空持仓数据.....')
        self._chichang = None

        return {'result': 'success', 'message': f'买入股票{security} 下单成功....'}
    
    def buy_margin(self, security, price, amount):
        # 买入股票
        self._toolbar_select('融资买入')

        # 股票代码
        logger.debug(f'开始输入股票代码：{security}')
        trade_code = self._main.child_window(auto_id="313", control_type="Edit")
        trade_code.click_input()
        trade_code.type_keys(security)

        # 买入价格
        logger.debug(f'开始输入股票价格：{price}')
        buy_price_edit = self._main.child_window(auto_id="314", control_type="Edit")
        buy_price_edit.set_focus()  
        buy_price_edit.set_text(price)

        # 买入数量
        logger.debug(f'开始输入股票数量：{amount}')
        buy_qty_edit = self._main.child_window(auto_id="315", control_type="Edit")
        buy_qty_edit.set_focus() 
        buy_qty_edit.set_text(amount)

        logger.debug(f'点击买入下单：{security}')
        self._main.child_window(title="下  单", auto_id="196", control_type="Button").click_input()

        logger.debug(f'买入确认：{security}')
        self._main.child_window(title="确认", auto_id="7015", control_type="Button").click_input()

        logger.debug(f'融资买入确认：{security}')
        self._main.child_window(title='提示').child_window(title="确认", auto_id="7015", control_type="Button").click_input()

        # 重置持仓数据
        logger.debug(f'置空持仓数据.....')
        self._chichang = None

        return {'result': 'success', 'message': f'买入股票{security} 下单成功....'}
    
    def sell(self, security, price, amount):
        # 买入股票
        self._toolbar_select('普通卖出')

        # 股票代码
        logger.debug(f'开始输入股票代码：{security}')
        trade_code = self._main.child_window(auto_id="12005", control_type="Pane")
        trade_code.click_input()
        trade_code.type_keys(security)

        # 买入价格
        logger.debug(f'开始输入股票价格：{price}')
        buy_price_edit = self._main.child_window(auto_id="12006", control_type="Edit")
        buy_price_edit.set_focus()  
        buy_price_edit.set_text(price)

        # 买入数量
        logger.debug(f'开始输入股票数量：{amount}')
        buy_qty_edit = self._main.child_window(auto_id="12007", control_type="Edit")
        buy_qty_edit.set_focus() 
        buy_qty_edit.set_text(amount)

        logger.debug(f'点击卖出下单：{security}')
        self._main.child_window(title="卖出下单", auto_id="2010", control_type="Button").click_input()

        logger.debug(f'卖出确认：{security}')
        self._main.child_window(title="卖出确认", auto_id="7015", control_type="Button").click_input()

        
        erro_confirm = self._main.child_window(title="确认", auto_id="7015", control_type="Button")
        if erro_confirm.exists():
            logger.debug(f'下单不成功：{security}')
            erro_confirm.click_input()
            return {'result': 'failed', 'message': f'卖出股票{security} 下单出错....'}
        
        # 重置持仓数据
        logger.debug(f'置空持仓数据.....')
        self._chichang = None

        return {'result': 'success', 'message': f'卖出股票{security} 下单成功....'}
    
    def _close_pop_up_dailog(self):
        """
        关闭所有弹出窗口
        """
        def try_to_close():
            closed = False
            for id in ('489','7015','2'):
                try:
                    self._main.child_window(auto_id=id,control_type="Button").click_input()
                    logger.debug(f'点击Button：{id}')
                    closed = True
                except:
                    pass
            if not closed:
                raise Exception('点击关闭按钮不成功.....')
            
        
        while len(self._app.windows(class_name="#32770", title='CLIBVERIFY')) > 0:
            for window in self._app.windows(class_name="#32770", title='CLIBVERIFY'):
                try:
                    window.set_focus()
                    logger.debug(f'关闭窗口：{window.window_text()}')
                    send_keys('{ENTER}')
                except Exception as e:
                    logger.warning(f'关闭窗口 {window.window_text()} 出错, 错误信息：{e}')

        if self._main is not None:            
            windows = self._main.children(class_name="#32770")
            for dialog in windows:
                try:
                    logger.debug(f'关闭弹出对话框：{dialog.window_text()}')
                    try_to_close()
                except Exception as e:
                    logger.warning(f'关闭弹出对话框{dialog.window_text()}出错.., 错误信息：{e}')

    def write_control_identifiers(self):
        # 写入控件信息
        original_stdout = sys.stdout
        try:
            with open("control_identifiers.log", "w", encoding="utf-8") as f:
                sys.stdout = f
                self._main.print_control_identifiers()
        finally:
            sys.stdout = original_stdout
    
if __name__ == '__main__':
    from dotenv import load_dotenv
    from gj_util import setup_logging
    import os

    setup_logging('gj.log')
    load_dotenv()
    account = os.getenv('ACCOUNT')
    password = os.getenv('PASSWORD')
    exe_path = os.getenv('EXE_PATH')
    logger.debug(f'{account}, {password} {exe_path}')
    
    user  = GJClientTrader(account,password,exe_path)

    user.login()
    user._toolbar_select('持仓')

