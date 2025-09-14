import logging
import pywinauto

logger = logging.getLogger(__name__)

class GJWin32Backend(object):
    def __init__(self,exe_path):
        self._exe_path = exe_path
        self._app = None

    @property
    def app(self):
        if self._app is None:
            self._app = pywinauto.Application(backend='win32').connect(path=self._exe_path, timeout=10)
        return self._app

    def get_dailoag_message(self):
        logger.info(f'开始获取提示框内容....')

        dialog = self.app.window(title="提示") 
        logger.debug(f'对话框 提示 出现....')
        delegate_texts = [x.window_text() for x in dialog.children() if '委托' in x.window_text()]
        message = '\n'.join(delegate_texts)
        message = message.replace('\n', '').replace('\r', '')
        logger.debug(f'提示框消息：{message}')
        dialog.Button1.click_input()
        return message
    
