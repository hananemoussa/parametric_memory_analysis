from memory_study.writers.d2l import D2LWriter
from memory_study.writers.partition_shift import preprocess_d2l_shifted
import memory_study.writers.d2l as module
class D2LShiftedWriter(D2LWriter):
 def write(self,*args,**kwargs):
  original=module.preprocess;module.preprocess=preprocess_d2l_shifted
  try:return super().write(*args,**kwargs)
  finally:module.preprocess=original
 def validate_native(self,*args,**kwargs):
  original=module.preprocess;module.preprocess=preprocess_d2l_shifted
  try:return super().validate_native(*args,**kwargs)
  finally:module.preprocess=original
