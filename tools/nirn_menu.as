   // ===== Nirn's Main Menu: drawer row + title (added to Untarnished UI / Dear Diary DM StartMenu) =====
   // The original MainList keeps doing the work (selection, sounds, game calls) out of sight;
   // this row only mirrors it. Stage is 1280x720, assets are drawn at 1080p and scaled by 2/3.
   var nirnUI;
   var nirnOpen = false;
   var nirnProg = 0;
   var nirnLast = 0;
   var nirnItems;
   var nirnRowW = 0;
   function NirnInit()
   {
      var owner = this;
      this.Logo_mc._visible = false;
      this.MainListHolder._x = -5000;
      var ui = _root.createEmptyMovieClip("NirnUI_mc",_root.getNextHighestDepth());
      this.nirnUI = ui;
      var t = ui.createEmptyMovieClip("title_mc",1);
      t.createEmptyMovieClip("img",1).loadMovie("nirnmainmenu/title.swf");
      t._xscale = 66.667;
      t._yscale = 66.667;
      t._x = @TITLE_X@;
      t._y = @TITLE_Y@;
      var r = ui.createEmptyMovieClip("rule_mc",2);
      r.createEmptyMovieClip("img",1).loadMovie("nirnmainmenu/rule.swf");
      r._xscale = 66.667;
      r._yscale = 66.667;
      r._x = @RULE_X@;
      r._y = @RULE_Y@;
      var row = ui.createEmptyMovieClip("row_mc",3);
      row._x = @ROW_X@;
      row._y = @ROW_Y@;
      var m = ui.createEmptyMovieClip("mask_mc",4);
      m.beginFill(16777215,100);
      m.moveTo(0,0);
      m.lineTo(100,0);
      m.lineTo(100,64);
      m.lineTo(0,64);
      m.lineTo(0,0);
      m.endFill();
      m._x = @ROW_X@ - 8;
      m._y = @ROW_Y@ - 10;
      m._xscale = 0;
      row.setMask(m);
      this.nirnItems = [];
      this.nirnLast = getTimer();
      ui.onEnterFrame = function()
      {
         owner.NirnTick();
      };
      ui.onMouseMove = function()
      {
         owner.NirnActivity(1);
      };
      ui.onMouseDown = function()
      {
         owner.NirnActivity(2);
      };
   }
   function NirnKey(aiIndex)
   {
      if(aiIndex == CONTINUE_INDEX)
      {
         return "continue";
      }
      if(aiIndex == NEW_INDEX)
      {
         return "new";
      }
      if(aiIndex == LOAD_INDEX)
      {
         return "load";
      }
      if(aiIndex == QUIT_INDEX)
      {
         return "quit";
      }
      return undefined;
   }
   function NirnWidth(strKey)
   {
@WIDTHS@
      return 120;
   }
   function NirnBuild()
   {
      var owner = this;
      var row = this.nirnUI.row_mc;
      var i = 0;
      while(i < this.nirnItems.length)
      {
         this.nirnItems[i].removeMovieClip();
         i = i + 1;
      }
      this.nirnItems = [];
      var e = this.MainList.entryList;
      var x = 0;
      var d = 1;
      var key;
      var it;
      var sp;
      i = 0;
      while(i < e.length)
      {
         key = this.NirnKey(e[i].index);
         if(key != undefined)
         {
            if(d > 1)
            {
               sp = row.createEmptyMovieClip("sep" + d,d);
               d = d + 1;
               sp.createEmptyMovieClip("img",1).loadMovie("nirnmainmenu/sep.swf");
               sp._xscale = 66.667;
               sp._yscale = 66.667;
               sp._x = x + 13.333;
               sp._y = 13;
               sp.nirnIdx = -1;
               this.nirnItems.push(sp);
               x = x + 30.667;
            }
            it = row.createEmptyMovieClip("item" + d,d);
            d = d + 1;
            it.createEmptyMovieClip("n",1).loadMovie("nirnmainmenu/lbl_" + key + "_n.swf");
            it.createEmptyMovieClip("s",2).loadMovie("nirnmainmenu/lbl_" + key + "_s.swf");
            it._xscale = 66.667;
            it._yscale = 66.667;
            it._x = x;
            it._y = 0;
            it.nirnIdx = i;
            it.onRollOver = function()
            {
               owner.NirnHover(this.nirnIdx);
            };
            it.onRelease = function()
            {
               owner.NirnPress(this.nirnIdx);
            };
            this.nirnItems.push(it);
            x = x + this.NirnWidth(key) * 0.66667;
         }
         i = i + 1;
      }
      this.nirnRowW = x + 16;
   }
   function NirnSetOpen(abOpen)
   {
      this.nirnOpen = abOpen;
      var e;
      var s;
      var i;
      if(abOpen)
      {
         e = this.MainList.entryList;
         s = this.MainList.selectedIndex;
         if(s == undefined || s < 0 || s >= e.length || e[s].disabled)
         {
            i = 0;
            while(i < e.length && e[i].disabled)
            {
               i = i + 1;
            }
            if(i < e.length)
            {
               this.MainList.selectedIndex = i;
            }
         }
         gfx.io.GameDelegate.call("PlaySound",["UIMenuFocus"]);
      }
   }
   function NirnActivity(aiKind)
   {
      this.nirnLast = getTimer();
      if(!this.nirnOpen && this.strCurrentState == MAIN_STATE)
      {
         if(aiKind != 1 || _root._xmouse < 170 && _root._ymouse > 590)
         {
            this.NirnSetOpen(true);
         }
      }
   }
   function NirnHover(aiIdx)
   {
      this.nirnLast = getTimer();
      if(!this.nirnOpen || this.strCurrentState != MAIN_STATE)
      {
         return undefined;
      }
      if(!this.MainList.entryList[aiIdx].disabled && this.MainList.selectedIndex != aiIdx)
      {
         this.MainList.selectedIndex = aiIdx;
         gfx.io.GameDelegate.call("PlaySound",["UIMenuFocus"]);
      }
   }
   function NirnPress(aiIdx)
   {
      this.nirnLast = getTimer();
      if(!this.nirnOpen || this.strCurrentState != MAIN_STATE || this.nirnProg < 0.6)
      {
         return undefined;
      }
      this.MainList.selectedIndex = aiIdx;
      this.onMainButtonPress({entry:this.MainList.entryList[aiIdx]});
   }
   function NirnTick()
   {
      var st = this.strCurrentState;
      var inMain = st == MAIN_STATE;
      var ui = this.nirnUI;
      ui._visible = st.indexOf("Main") == 0 || st.indexOf("PressStart") == 0;
      if(this.nirnOpen && inMain && getTimer() - this.nirnLast > 15000)
      {
         this.nirnOpen = false;
      }
      var tgt = 0;
      if(this.nirnOpen && inMain)
      {
         tgt = 1;
      }
      this.nirnProg = this.nirnProg + (tgt - this.nirnProg) * 0.16;
      if(Math.abs(tgt - this.nirnProg) < 0.003)
      {
         this.nirnProg = tgt;
      }
      ui.mask_mc._xscale = this.nirnProg * this.nirnRowW;
      ui.row_mc._visible = this.nirnProg > 0.01;
      ui.title_mc._alpha = 100 - 80 * this.nirnProg;
      var sel = this.MainList.selectedIndex;
      var i = 0;
      var it;
      while(i < this.nirnItems.length)
      {
         it = this.nirnItems[i];
         if(it.nirnIdx >= 0)
         {
            it.s._visible = it.nirnIdx == sel;
            it.n._visible = it.nirnIdx != sel;
            if(this.MainList.entryList[it.nirnIdx].disabled)
            {
               it._alpha = 35;
            }
            else
            {
               it._alpha = 100;
            }
         }
         i = i + 1;
      }
   }
   // ===== end Nirn's Main Menu =====
