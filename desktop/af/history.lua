local M={}
function M.new(copy,value)
 local self={undo={},redo={},value=copy(value)}
 function self:commit(v)
  self.undo[#self.undo+1]=copy(self.value);if #self.undo>100 then table.remove(self.undo,1) end
  self.value=copy(v);self.redo={}
 end
 function self:back()
  if #self.undo==0 then return false end
  self.redo[#self.redo+1]=copy(self.value);self.value=table.remove(self.undo);return true
 end
 function self:forward()
  if #self.redo==0 then return false end
  self.undo[#self.undo+1]=copy(self.value);self.value=table.remove(self.redo);return true
 end
 return self
end
return M
