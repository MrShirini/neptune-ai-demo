import logging
from datetime import datetime
import traceback
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import NoResultFound

from config import HOME

engine = create_engine(f"sqlite:///{HOME}db.sqlite", poolclass=QueuePool,
                       pool_recycle=1800, connect_args={'check_same_thread': False})

Base = declarative_base()


class UserData(Base):
    __tablename__ = 'neptune'

    user_id = Column(Integer, primary_key=True,
                     autoincrement=True, unique=True)
    chat_id = Column(Integer, unique=True)
    username = Column(String)
    firstname = Column(String)
    lastname = Column(String)
    time_joined = Column(DateTime)
    total_usage = Column(Integer, default=15000)
    limiter = Column(Integer, default=15000)
    language = Column(String, default="fa")
    model = Column(String, default="gemini-flash")
    referral_number = Column(Integer, default=0)
    # expiration_time = Column(DateTime)


# add referal number

Base.metadata.create_all(bind=engine)  # Create tables if not exist
Session = sessionmaker(bind=engine)


def user_exists(chat_id):
    session = Session()

    try:
        user = session.query(UserData).filter_by(chat_id=chat_id).first()

        if user:
            return True
        else:
            return False
    except Exception as e:
        return False  # Handle any exception
    finally:
        session.close()


def decrease_total_usage(chat_id, usage):
    session = Session()

    try:
        user = session.query(UserData).filter_by(chat_id=chat_id).first()

        user.total_usage -= usage
        logging.info(f'user_id:{chat_id} with {user.total_usage} tokens')
        session.commit()
        return True
    # Not enough usage available or user not found
    except NoResultFound:
        return False  # User not found
    except Exception as e:
        logging.error(e)
        return False
    finally:
        session.close()


def reset_total_usage_to_limiter_all():
    session = Session()
    updated_users = []
    try:
        users = session.query(UserData).all()

        for user in users:
            if user.total_usage < user.limiter:
                user.total_usage = user.limiter
                updated_users.append(user.chat_id)

            if user.chat_id in [1140242113, 30680607]:  # Assuming this is a special case
                user.total_usage = 100000

        session.commit()
        return updated_users  # Return the list of updated user chat_ids
    except Exception as e:
        logging.error(f"Error in reset_total_usage_to_limiter_all: {e}")
        session.rollback()  # Rollback in case of an error
        return []
    finally:
        session.close()


def get_all_users():
    session = Session()

    try:
        users = session.query(UserData).all()

        if users:
            return users
        else:
            return False  # No users found
    except Exception as e:
        return False  # Handle any exception
    finally:
        session.close()


def reset_total_limit_to_20():
    session = Session()

    try:
        users = session.query(UserData).all()

        if users:
            for user in users:
                user.limiter = 15000

            session.commit()
            return True
        else:
            return False  # No users found
    except Exception as e:
        return False  # Handle any exception
    finally:
        session.close()


def reset_all_to_gemini():
    session = Session()

    try:
        users = session.query(UserData).all()

        if users:
            for user in users:
                user.model = 'gemini-flash'

            session.commit()
            return True
        else:
            return False  # No users found
    except Exception as e:
        return False  # Handle any exception
    finally:
        session.close()


def increase_limit(chat_id, add_to_limit):
    session = Session()

    try:
        user = session.query(UserData).filter_by(chat_id=chat_id).first()
        if user:
            user.limiter += add_to_limit
            session.commit()
            return True
        else:
            return False  # Not enough usage available
    except NoResultFound:
        return False  # User not found
    finally:
        session.close()


# function to add user
def add_user(chat_id, username, firstname, lastname, time_joined=datetime.now(), total_usage=22000, limiter=17000):
    session = sessionmaker(bind=engine)()

    try:
        new_user = UserData(
            chat_id=chat_id,
            username=username,
            firstname=firstname,
            lastname=lastname,
            time_joined=time_joined,
            total_usage=total_usage,
            limiter=limiter
        )
        session.add(new_user)
        session.commit()
        return True
    except Exception as e:
        # logging.error(f"An error occurred: {e}")
        # logging.error(traceback.format_exc())
        session.rollback()
        return False
    finally:
        session.close()


def add_usage(chat_id, add_to_usage, time=None):
    session = Session()

    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()
        # if time:

        if user_data:
            user_data.total_usage += add_to_usage
        session.commit()
        return True
    except Exception as e:
        logging.error(f"An error occurred: {e}")
        logging.error(traceback.format_exc())
        session.rollback()
        return False
    finally:
        session.close()


def set_model(chat_id, model):
    session = Session()

    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()

        if user_data:
            user_data.model = model

        session.commit()
    except Exception as e:
        logging.error(f"An error occurred: {e}")
        logging.error(traceback.format_exc())
        session.rollback()
    finally:
        session.close()


def get_model(chat_id):
    session = Session()

    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()
        return user_data.model
    except Exception as e:
        logging.error(f"An error occurred: {e}")
        logging.error(traceback.format_exc())
        return False
    finally:
        session.close()


def get_referral_number(chat_id):
    session = Session()

    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()
        return user_data.referral_number
    except Exception as e:
        logging.error(f"An error occurred: {e}")
        logging.error(traceback.format_exc())
        return False
    finally:
        session.close()


def add_referral_number(chat_id):
    session = Session()
    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()

        if user_data is None:
            # Handle the case where the user does not exist, if necessary
            return False

        if user_data.referral_number is None:
            user_data.referral_number = 1
        else:
            user_data.referral_number += 1

        session.commit()
        return True  # Return True to indicate success

    except Exception as e:
        logging.error(f"Error in add_referral_number for chat_id {chat_id}: {e}")
        session.rollback()  # Rollback in case of an error
        return False
    finally:
        session.close()


def set_language(chat_id, language):
    session = Session()
    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()
        if user_data:
            user_data.language = language  # Corrected column name
            session.commit()
        else:
            print(f"No user found with chat_id: {chat_id}")
    except Exception as e:

        logging.error(f"An error occurred: {e}")
        logging.error(traceback.format_exc())
        session.rollback()
    finally:
        session.close()


def get_language(chat_id):
    session = Session()
    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()
        if user_data is None:
            return None  # or a default value like "en"
        return user_data.language
    finally:
        session.close()


def get_usage(chat_id):
    session = Session()
    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()
        if user_data is None:
            return None  # or a default value like "en"
        return user_data.total_usage
    finally:
        session.close()


def get_daily_limit(chat_id):
    session = Session()
    try:
        user_data = session.query(UserData).filter_by(chat_id=chat_id).first()
        if user_data is None:
            return None  # or a default value like "en"
        return user_data.limiter
    finally:
        session.close()
