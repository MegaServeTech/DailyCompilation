import re
from config import UNMATCHED_LOGS_FILE

def categorize_message(row, unmatched_path=UNMATCHED_LOGS_FILE):
    message = str(row.get('message', '')).strip().lower()
    log_type = str(row.get('log_type', '')).strip().lower()

     # ----- WARNING rules -----
    if log_type == 'warning' and 'stopped due to sqoff / end time setting' in message:
        return 'W13A'
    elif log_type == 'warning' and 'portfolio already completed; further execution stopped for the option portfolio' in message:
        return 'W26A'
    elif log_type == 'warning' and 'portfolio already underexit; further execution stopped for the option portfolio' in message:
        return 'W2A'
    elif log_type == 'warning' and 'under sqoff or sqoff already done. exit stopped for the option portfolio' in message:
        return 'W14A'
    elif log_type == 'warning' and 'trading is not started; user margins are failed to refresh' in message:
        return 'W9A'
    elif log_type == 'warning' and 'broker feed logout. please start and stop trading again' in message:
        return 'W20D'
    elif log_type == 'warning' and 'broker feed closed,broker feed connected,broker feed disconnected. trying reconnecting again...,broker feed logout. please start and stop trading again' in message:
        return 'W20E'
    elif log_type == 'warning' and 'trading is not started; orderbook failed to refresh' in message:
        return 'W17A'
    elif log_type == 'warning' and 'reexecute_at_opposite_leg_ltp stopped due to counts' in message:
        return 'W7A'
    elif log_type == 'warning' and 'no record in strategies to export' in message:
        return 'W27A'
    elif log_type == 'warning' and 'reset can be done only for completed / stopped portfolios or after market hours' in message:
        return 'W28A'
    elif log_type == 'warning' and 'please check your internet connection' in message:
        return 'W16A'
    elif log_type == 'warning' and message.startswith('maximum feed subscribing limit is over'):
        return 'W24A'
    elif log_type == 'warning' and 'no record in orders summary to export' in message:
        return 'W25A'
    elif log_type == 'warning' and 'no record in user settings to export' in message:
        return 'W19A'
    elif log_type == 'warning' and 'already under exit execution for user' in message:
        return 'W4A'
    elif log_type == 'warning' and 'sqoff already performed' in message and 'if any positions left; then stop trading then start trading and then perform user sqoff again' in message:
        return 'W8A'
    elif log_type == 'warning' and 'trading is stopped; order rejected' in message:
        return 'W10A'
    elif log_type == 'warning' and 'stopped due to runondays setting' in message:
        return 'W3A'
    elif log_type == 'warning' and 'pyramiding stopped due to counts' in message:
        return 'W5A'
    elif log_type == 'warning' and 'reentry stopped due to counts; on leg' in message:
        return 'W6A'
    elif log_type == 'warning' and 'broker feed disconnected' in message:
        return 'W20C'
    elif log_type == 'warning' and 'broker feed connected' in message:
        return 'W20B'
    elif log_type == 'warning' and 'is not enabled' in message:
        return 'W11A'
    elif log_type == 'warning' and 'broker feed closed' in message:
        return 'W20A'
    elif log_type == 'warning' and 'squareoff already performed and trading is stopped' in message:
        return 'W8C'
    elif log_type == 'warning' and message.startswith('squareoff already performed for user'):
        return 'W8D'
    elif log_type == 'warning' and message.startswith('exiting all other legs as option leg'):
        return 'W22A'
    elif log_type == 'warning' and message.startswith('execution already completed for user'):
        return 'W12A'
    elif log_type == 'warning' and message.startswith('reexecuteleg stopped due to counts'):
        return 'W18A'
    elif log_type == 'warning' and message.startswith('adding leg for monitoring leg id'):
        return 'W1A'
    elif log_type == 'warning' and message.startswith('mismatch in userid'):
        return 'W21A'
    elif log_type == 'warning' and 'due to max profit / loss hit or sqoff already performed' in message:
        return 'W8B'
    elif log_type == 'warning' and ('broker feed disconnected. trying reconnecting again' in message or ('broker feed disconnected' in message and 'trying reconnecting again' in message)):
        return 'W20E'
    elif log_type == 'warning' and 'admin role is required to modify the multi-leg security settings' in message:
        return 'W15A'
    elif log_type == 'warning' and message.startswith('failed to calculate price for modifying limit order for orderid'):
        return 'W23A'
    elif log_type == 'warning' and 'invalid parameters in tradingview signal' in message:
        return 'W29A'
    elif log_type == 'warning' and 'no record in holdings to export.' in message:
        return 'W32A'
    elif log_type == 'warning' and 'yel not ready for transaction' in message:
        return 'W30A'
    elif log_type == 'warning' and 'login failed' in message:
        return 'W31A'
    elif log_type == 'warning' and 'above/below max chase price' in message:
        return 'W33A'

    # ----- ERROR rules -----
    elif log_type == 'error' and 'token not found error from api: check if you have logged in from any other computer or application using the same api details' in message:
        return 'E34A'
    elif log_type == 'error' and 'option portfolio not retrived due to sqofftime already passed' in message:
        return 'E19A'
    elif log_type == 'error' and 'problem in broker feed; stop and start trading again' in message:
        return 'E8A'
    elif log_type == 'error' and 'adjustment failed as no active user portfolio found' in message:
        return 'E30A'
    elif log_type == 'error' and 'failed to get positions; squareoff failed' in message:
        return 'E13B'
    elif log_type == 'error' and 'no logged in user found for strategy tag' in message:
        return 'E7A'
    elif log_type == 'error' and 'error - no logged in user found for strategy' in message:
        return 'E7B'
    elif log_type == 'error' and 'no active user found for login' in message:
        return 'E2C'
    elif log_type == 'error' and 'product: mis; error: failure' in message:
        return 'E26A'
    elif log_type == 'error' and 'login failed! error' in message: 
        return 'E1G'
    elif log_type == 'error' and ('unable to fetch positions or no positions exists for' in message or 'squareoff aborted' in message):
        return 'E13A'
    elif log_type == 'error' and 'sqoff already performed' in message:
        return 'E11A'
    elif log_type == 'error' and 'login failed! error: api service is down with error code: notfound' in message:
        return 'E1A'
    elif log_type == 'error' and 'session is getting expired which can impact performance seriously' in message:
        return 'E23A'
    elif log_type == 'error' and 'login failed! error: object reference not set to an instance' in message:
        return 'E1E'
    elif log_type == 'error' and 'due to max profit / loss hit or sqoff already performed' in message:
        return 'E14A'
    elif log_type == 'error' and message.startswith('master mismatch found which was corrected for leg id'):
        return 'E5A'
    elif log_type == 'error' and 'login failed! error: invalid input : wrong password' in message:
        return 'E1D'
    elif log_type == 'error' and 'an error occurred while sending the request' in message:
        return 'E32A'
    elif log_type == 'error' and 'response: error - dupicate signal found and cannot be processed further' in message:
        return 'E10A'
    elif log_type == 'error' and 'response: error - duplicate signal found and cannot be processed further' in message:
        return 'E10A'
    elif log_type == 'error' and 'market order or price 0 is not allowed for algo enabled orders' in message:
        return 'E18A'
    elif log_type == 'error' and message.startswith('stop and then start trading again if you wanted to use strategy tag'):
        return 'E27A'
    elif log_type == 'error' and 'response: error - strategy default is not enabled' in message:
        return 'E35A'
    elif log_type == 'error' and 'squareoff already performed and trading is stopped' in message:
        return 'E29A'
    elif log_type == 'error' and 'market: entered invalid credentials' in message:
        return 'E1H'
    elif log_type == 'error' and 'market: your account has been deactivated' in message:
        return 'E1I'
    elif log_type == 'error' and message.startswith('range wasn\'t available for underlying'):
        return 'E9A'
    elif log_type == 'error' and message.startswith('exit position(s): no logged-in user'):
        return 'E2B'
    elif log_type == 'error' and message.startswith('error while placing order for exchg'):
        return 'E17A'
    elif log_type == 'error' and 'already exists; skipped importing' in message:
        return 'E33A'
    elif log_type == 'error' and message.startswith('unable to set the proxy for user'):
        return 'E25A'
    elif log_type == 'error' and 'market api login failed for user' in message:
        return 'E1C'
    elif log_type == 'error' and 'msg: error occurred while placing the order' in message:
        return 'E6A'
    elif log_type == 'error' and 'your api credential expired;please contact admin' in message:
        return 'E1B'
    elif log_type == 'error' and message.startswith('user is not logged-in; order failed for legid'):
        return 'E1J'
    elif log_type == 'error' and 'execution stopped on premium calculated as 0' in message:
        return 'E31A'
    elif log_type == 'error' and message.startswith('it seems some positions left open for userid'):
        return 'E4A'
    elif log_type == 'error' and 'user(s) already enabled / logged-in' in message:
        return 'E28A'
    elif log_type == 'error' and ('strategy tag' in message or 'not found or enabled for options portfolio' in message or 'failed to load' in message):
        return 'E12A'
    elif log_type == 'error' and ('strategy tag' in message or 'not found' in message or 'execution stopped' in message):
        return 'E12B'
    elif log_type == 'error' and 'response: error - no corresponding entry signal found; hence exit signals rejected' in message:
        return 'E21A'
    elif log_type == 'error' and 'this can seriously impact the portfolio for that user; take immediate action' in message:
        return 'E24A'
    elif log_type == 'error' and 'login failed! error: invalid input : user not enabled on : api' in message:
        return 'E1K'
    elif log_type == 'error' and 'noren) login failed! error: invalid input : change password' in message:
        return 'E1L'
    elif log_type == 'error' and 'login failed! error: invalid input : password expired' in message:
        return 'E1M'
    elif log_type == 'error' and 'login failed! error: user closed the browser without authentication' in message:
        return 'E1N'
    elif log_type == 'error' and 'login failed!' in message:
        return 'E1O'
    elif log_type == 'error' and 'premium canculated as 0' in message:
        return 'E20A'
    elif log_type == 'error' and 'was not set with any of the symbol mapping(s)' in message:
        return 'E22A'
    elif log_type == 'error' and 'you can try sqoff again' in message and 'sqoff order failed for symbol' in message:
        return 'E36A'
    elif log_type == 'error' and 'error: session expired' in message:
        return 'E37A'
    elif log_type == 'error' and 'strategy tag' in message and 'not found or enabled for options portfolio' in message and 'execution stopped for new leg(s)' in message:
        return 'E12C'
    elif log_type == 'error' and 'user sqoff is already under process' in message:
        return 'E15A'
    elif log_type == 'error' and 'sqoff already initiated / processed for legid' in message:
        return 'E16A'
    elif log_type == 'error' and 'login failed! error: invalid input : user blocked due to multiple wrong attempts' in message:
        return 'E1F'
    elif log_type == 'error' and 'exit position(s): no logged-in user: found; exit position failed' in message:
        return 'E2A'
    elif log_type == 'error' and message.startswith('failed to select strike for leg sno'):
        return 'E3A'
    elif log_type == 'error' and 'squareoff already performed for strategy tag' in message:
        return 'E38A'
    elif log_type == 'error' and 'position conversion failed: user' in message:
        return 'E39A'
    elif log_type == 'error' and 'user id' in message and 'options order' in message and 'failed to load' in message:
        return 'E40A'
    elif log_type == 'error' and 'error - entry signal was failed' in message:
        return 'E41A'
    elif log_type == 'error' and 'error while placing exit order for reqid:' in message:
        return 'E42A'
    elif log_type == 'error' and 'error: api respone timed_out' in message:
        return 'E43A'
    elif log_type == 'error' and 'failed as qantity calculated' in message:
        return 'E44A'
    elif log_type == 'error' and 'qty discrepancy' in message:
        return 'E45A'
    

    # ----- ATTENTION rules -----
    elif log_type == 'attention' and 'reason: red:\'mis\' orders are disallowed after system square off' in message:
        return 'A10A'
    elif log_type == 'attention' and 'reason: oems:rms : auto square off block' in message:
        return 'A10B'
    elif log_type == 'attention' and 'rms: auto square off block' in message:
        return 'A10C'
    elif log_type == 'attention' and 'reason: red:\'mis\' orders are disallowed after system square off' in message:
        return 'A10D'
    elif log_type == 'attention' and 'options portfolio end time is over' in message:
        return 'A11A'
    elif log_type == 'attention' and 'reason: 17181 : contract not traded. market order not allowed' in message:
        return 'A12A'
    elif log_type == 'attention' and re.search(r'reason:\s*17181\s*[:]? contract not traded\. market order not allowed', message, re.IGNORECASE):
        return 'A12A'
    elif log_type == 'attention' and 'reason: order cancelled' in message:
        return 'A13B'
    elif log_type == 'attention' and 'reason: saf:order is not open to cancel' in message:
        return 'A14A'
    elif log_type == 'attention' and 'reason: red:sqroff shortfall' in message:
        return 'A14B'
    elif log_type == 'attention' and 'reason: rms:square off order margin exceeds' in message:
        return 'A14C'
    elif log_type == 'attention' and 'order is not open to modify' in message:
        return 'A14D'
    elif log_type == 'attention' and 'sqoff already initiated / processed for legid' in message:
        return 'A15A'
    elif log_type == 'attention' and 'reason: options portfolio already completed for leg id' in message:
        return 'A16A'
    elif log_type == 'attention' and 'user is not logged-in; order failed' in message:
        return 'A17A'
    elif log_type == 'attention' and 'reason: product state closing' in message:
        return 'A18A'
    elif log_type == 'attention' and 'the order could have resulted in self trade' in message:
        return 'A19A'
    elif log_type == 'attention' and 'self trade order deleted' in message:
        return 'A19B'
    elif log_type == 'attention' and 'it seems that ltp stopped which bridge is trying to correct for user' in message:
        return 'A1A'
    elif log_type == 'attention' and 'reason: 103 - order cancelled' in message:
        return 'A20A'
    elif log_type == 'attention' and 'options sell used limit exceeded the user limit' in message:
        return 'A21A'
    elif log_type == 'attention' and 'proxy updated in runtime. in some cases; this can impact the under processing requests' in message:
        return 'A22A'
    elif log_type == 'attention' and 'non-compliant client code' in message:
        return 'A23A'
    elif log_type == 'attention' and 'reason: 210 - validation error. [limit price' in message:
        return 'A24A'
    elif log_type == 'attention' and 'reason: gateway:price should be within lowpricerange and highpricerange' in message:
        return 'A24B'
    elif log_type == 'attention' and 'reason: 16284 : the order price is out of the day?s price range' in message:
        return 'A24C'
    elif log_type == 'attention' and 'reason: oems:exchange host server is not running' in message:
        return 'A36A'
    elif log_type == 'attention' and 'reason: 17070 : the price is out of the current execution range' in message:
        return 'A37B'
    
    elif log_type == 'attention' and 'throttle limit exceeded' in message:
        return 'A34A'
    elif log_type == 'attention' and 'reason: red:block type:nonsqroff reason:block set due to mtom breach' in message:
        return 'A3A'
    elif log_type == 'attention' and 'mtm loss exceeds' in message:
        return 'A3B'
    elif log_type == 'attention' and 'order cancel_pending for leg id' in message:
        return 'A40A'
    elif log_type == 'attention' and 'portfolio square time is over' in message:
        return 'A4A'
    elif log_type == 'attention' and 'rms block [nonsqroff] at at block' in message:
        return 'A5A'
    elif log_type == 'attention' and 'reason: oems:rms : margin exceeds' in message:
        return 'A6A'
    elif log_type == 'attention' and 'rrm: collateral' in message:
        return 'A6B'
    elif log_type == 'attention' and 'margin shortfall/insufficient funds; required amount' in message:
        return 'A6C'
    elif log_type == 'attention' and 'isexit: false; reason: insufficient funds' in message:
        return 'A6D'
    elif log_type == 'attention' and 'reason: insufficient funds; required amount' in message:
        return 'A6E'
    elif log_type == 'attention' and 'reason: red:margin shortfall' in message:
        return 'A6F'
    elif log_type == 'attention' and '[only ioc order allowed in rrm mode]' in message:
        return 'A7A'
    elif log_type == 'attention' and 'current order price is less than intrinsic value' in message:
        return 'A8A'
    elif log_type == 'attention' and 'market order out of range' in message:
        return 'A9A'
    elif log_type == 'attention' and 'reason: market order out of range' in message:
        return 'A9B'
    elif log_type == 'attention' and 'reject orders based on order price alerts' in message:
        return 'A26C'
    elif log_type == 'attention' and ('oems:rms - order price' in message and 'not within option intrinsic value range' in message):
        return 'A24D'
    elif log_type == 'attention' and ('red:rule' in message and 'option price check excluding sl' in message and 'including square off order' in message):
        return 'A24E'
    elif log_type == 'attention' and 'order price has exceeded circuit limit' in message:
        return 'A24F'
    elif log_type == 'attention' and ('isexit: false; reason' in message and 'rms-check circuit limit' in message and 'limit exceeds' in message):
        return 'A24G'
    elif log_type == 'attention' and 'remarks:block due to t+5 ageing' in message:
        return 'A25A'
    elif log_type == 'attention' and 'blocked_due_to_ageing' in message:
        return 'A25B'
    elif log_type == 'attention' and 'security not traded for the day. market order not allowed' in message:
        return 'A26A'
    elif log_type == 'attention' and ('blockilliquidfocontracts' in message and 'illiquid contract' in message):
        return 'A26B'
    elif log_type == 'attention' and ('16419' in message and 'invalid data in the order packet' in message):
        return 'A27A'
    elif log_type == 'attention' and (('status is [suspended]' in message or 'status is suspended' in message) and 'reason: gateway:supplied client' in message):
        return 'A28A'
    elif log_type == 'attention' and ('17177' in message and 'invalid pan id' in message):
        return 'A29A'
    elif log_type == 'attention' and ('ora:exchange bfo not enabled for user' in message or 'ora:exchange nfo not enabled for user' in message):
        return 'A2A'
    elif log_type == 'attention' and 'reason: gateway:exchange details is missing for supplied client for selected exchange' in message:
        return 'A2B'
    elif log_type == 'attention' and 'exchange segment is expired for supplied dealer' in message:
        return 'A2C'
    elif log_type == 'attention' and 'pro client; cli order is not allowed for pro client' in message:
        return 'A30A'
    elif log_type == 'attention' and ('16795' in message and 'order cancelled due to voluntary close out' in message):
        return 'A31A'
    elif log_type == 'attention' and 'reason: cancellation initiated by oms' in message:
        return 'A32A'
    elif log_type == 'attention' and 'gateway:rejected by gateway' in message:
        return 'A33A'
    elif log_type == 'attention' and 'target exchange adapter is not connected to exchange' in message:
        return 'A35A'
    elif log_type == 'attention' and 'adapter disconnected' in message:
        return 'A35B'
    elif log_type == 'attention' and ('10008' in message and 'price not in lpp range' in message):
        return 'A37A'
    elif log_type == 'attention' and 'the trading system is not available for trading' in message:
        return 'A43A'
    elif log_type == 'attention' and 'sell exposure limit for options' in message:
        return 'A44A'
    elif log_type == 'attention' and 'yel:yel not ready for transaction no action required from user!.' in message:
        return 'A42A'
    elif log_type == 'attention' and 'oems:rms block [all] at block set for entitytype' in message:
        return 'A45A'
    elif log_type == 'attention' and 'oems:rms-checkoptionsstrikepricebasedonspotprice' in message:
        return 'A46A'
    elif log_type == 'attention' and 'reason: red:rule:{check option intrinsic value}' in message:
        return 'A47A'
    elif log_type == 'attention' and 'option portfolio marked as completed' in message:
        return 'A53A'
    elif log_type == 'attention' and 'contact to your respective branch' in message:
        return 'A54A'
    elif log_type == 'attention' and 'intraday product blocked' in message:
        return 'A55A'
    # elif log_type == 'attention' and 'order rejected for leg id' in message and 'isexit: true; reason' in message:
    #     return 'A38A'
    elif log_type == 'attention' and 'order cancelled for leg id' in message and 'isexit: true; reason' in message:
        return 'A39A'
    elif log_type == 'attention' and 'has not permission on supplied ordertype' in message:
        return 'A48A'
    elif log_type == 'attention' and 'transaction not allowed in current instrument state' in message:
        return 'A52A'
    elif log_type == 'attention' and 'status is [deactivated]' in message:
        return 'A49A'
    elif log_type == 'attention' and 'service not available' in message:
        return 'A50A'
    elif log_type == 'attention' and 'the price is out of the current lpp range' in message:
        return 'A37C'
    elif log_type == 'attention' and 'red:rule:{turnover limit}' in message:
        return 'A51A'
    elif log_type == 'attention' and ('isexit: true; reason: .' in message or 'isexit: false; reason: .' in message):
        return 'A13A'
    elif log_type == 'attention' and ('isexit: true; reason:' in message or 'isexit: false; reason:' in message):
        return 'A13A'
    if log_type == 'attention' and re.search(r'reason:\s*gateway\s*:\s*supplied\s*client.*has\s*not\s*permission\s*on\s*supplied\s*producttype', message, re.IGNORECASE):
        return 'A41A'
    
    

    # ---- CHANGED: Do NOT write unmatched logs to file (performance) ----
    return None