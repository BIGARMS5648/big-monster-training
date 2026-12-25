"""미리보기 여러 장을 한 장으로: python sheet.py 결과 폭 파일..."""
import sys, cv2, numpy as np
out, w, fs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
im = [cv2.imread(f) for f in fs]; im = [cv2.resize(i, (w, int(i.shape[0] * w / i.shape[1])), interpolation=cv2.INTER_AREA) for i in im if i is not None]
n = 2 if len(im) > 3 else 1; rows = [np.hstack((im[i:i + n] + [np.zeros_like(im[0])] * n)[:n]) for i in range(0, len(im), n)]; cv2.imwrite(out, np.vstack(rows))
