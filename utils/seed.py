"""재현성을 위한 시드 고정 (이론편 11.6절 참조)"""
import os
import random
import numpy as np


def set_seed(seed=42, deterministic=False):
    """무작위성이 개입하는 모든 곳의 시드를 고정한다.

    이론편 11.6절에서 다룬 세 곳을 모두 다룬다.
      1) 가중치 초기화
      2) 데이터 셔플
      3) 샘플링

    deterministic=True 로 하면 cuDNN 이 결정론적 알고리즘을 쓰도록 설정한다 (느려질 수 있다).
    그래도 일부 연산은 비결정적일 수 있고, 장치·버전이 다르면 결과가 달라질 수 있다.
    """
    random.seed(seed)
    np.random.seed(seed)
    # 새로 시작하는 Python 프로세스에 적용된다.
    # (이미 실행 중인 현재 프로세스의 문자열 해시 초기값은 바뀌지 않는다)
    os.environ["PYTHONHASHSEED"] = str(seed)

    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
        if deterministic:
            torch.backends.cudnn.deterministic = True
            torch.backends.cudnn.benchmark = False
    except ImportError:
        pass

    return seed
