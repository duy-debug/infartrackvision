from statemachine import StateMachine, State
import logging

logger = logging.getLogger(__name__)

class SourceStateMachine(StateMachine):
    idle = State('Idle', initial=True)
    initialized = State('Initialized')
    grabbing = State('Grabbing')
    stopped = State('Stopped')

    initialize = idle.to(initialized)
    start_grabbing = initialized.to(grabbing)
    stop_grabbing = grabbing.to(stopped)
    reset = stopped.to(idle) | initialized.to(idle)

    def on_initialize(self):
        logger.info("Source initialized")

    def on_start_grabbing(self):
        logger.info("Source started grabbing")

    def on_stop_grabbing(self):
        logger.info("Source stopped grabbing")

    def on_reset(self):
        logger.info("Source reset to idle")